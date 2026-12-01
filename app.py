import os
import sys
import json
import sqlite3
import re
import shutil
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file, g

if getattr(sys, 'frozen', False):
    template_folder = os.path.join(sys._MEIPASS, 'templates')
    application_path = os.path.dirname(sys.executable)
else:
    template_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates')
    application_path = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder=template_folder)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB upload limit

# Multi-company support
COMPANIES_DIR = os.path.join(application_path, 'companies')
REGISTRY_FILE = os.path.join(application_path, 'companies_registry.json')
DATABASE = os.path.join(application_path, 'solar.db')  # default fallback
ACTIVE_COMPANY_ID = None

os.makedirs(COMPANIES_DIR, exist_ok=True)


def load_registry():
    if os.path.exists(REGISTRY_FILE):
        with open(REGISTRY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'companies': []}


def save_registry(registry):
    with open(REGISTRY_FILE, 'w', encoding='utf-8') as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)


def get_company_db_path(company_id):
    return os.path.join(COMPANIES_DIR, f'{company_id}.db')


def set_active_database(company_id):
    global DATABASE, ACTIVE_COMPANY_ID
    DATABASE = get_company_db_path(company_id)
    ACTIVE_COMPANY_ID = company_id


def migrate_legacy_db():
    """If solar.db exists and no registry, migrate it as the first company."""
    legacy_db = os.path.join(application_path, 'solar.db')
    registry = load_registry()
    if os.path.exists(legacy_db) and len(registry['companies']) == 0:
        import uuid
        company_id = str(uuid.uuid4())[:8]
        dest = get_company_db_path(company_id)
        shutil.copy2(legacy_db, dest)
        # Try to get some stats from it
        try:
            db = sqlite3.connect(dest)
            db.row_factory = sqlite3.Row
            purchases = db.execute('SELECT COUNT(*) FROM purchases').fetchone()[0]
            sales = db.execute('SELECT COUNT(*) FROM sales').fetchone()[0]
            db.close()
        except Exception:
            purchases = 0
            sales = 0
        registry['companies'].append({
            'id': company_id,
            'name': 'My Solar Company',
            'code': '',
            'address': '',
            'gstin': '',
            'contact': '',
            'email': '',
            'status': 'Active',
            'created_at': datetime.now().isoformat(),
            'last_opened': datetime.now().isoformat()
        })
        save_registry(registry)
        print(f"[MIGRATION] Legacy solar.db migrated as company '{company_id}'")


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def to_dict(row):
    return dict(row) if row else None


def format_indian_date(iso_date_str):
    """Converts YYYY-MM-DD to DD-MM-YYYY"""
    if not iso_date_str:
        return ""
    try:
        parts = iso_date_str.split('-')
        if len(parts) == 3 and len(parts[0]) == 4:
            return f"{parts[2]}-{parts[1]}-{parts[0]}"
        return iso_date_str
    except Exception:
        return iso_date_str


def get_next_purchase_number(db):
    cursor = db.cursor()
    cursor.execute('SELECT purchase_number FROM purchases ORDER BY id DESC LIMIT 1')
    row = cursor.fetchone()
    if row and row['purchase_number']:
        last_num = row['purchase_number']
        # Extract numeric portion e.g. PUR-000125 -> 125
        match = re.search(r'(\d+)', last_num)
        if match:
            next_val = int(match.group(1)) + 1
            return f"PUR-{next_val:06d}"
    
    # Check count of purchases
    cursor.execute('SELECT COUNT(*) FROM purchases')
    count = cursor.fetchone()[0]
    return f"PUR-{count + 1:06d}"


def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    cursor = db.cursor()

    # Check for legacy schema or missing columns (e.g. from previous prototype)
    need_full_rebuild = False

    # Check if old tables like 'companies' or 'purchase_headers' exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('companies', 'purchase_headers')")
    if cursor.fetchall():
        need_full_rebuild = True

    # Check parties table columns
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='parties'")
    if cursor.fetchone():
        party_cols = [r['name'] for r in cursor.execute("PRAGMA table_info(parties)").fetchall()]
        if 'mobile' not in party_cols or 'gst_number' not in party_cols or 'status' not in party_cols:
            need_full_rebuild = True

    # Check items table columns
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='items'")
    if cursor.fetchone():
        item_cols = [r['name'] for r in cursor.execute("PRAGMA table_info(items)").fetchall()]
        if 'watt_capacity' not in item_cols or 'dcr' not in item_cols or 'serial_required' not in item_cols or 'status' not in item_cols:
            need_full_rebuild = True

    # Check purchases table
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='purchases'")
    if not cursor.fetchone() and not need_full_rebuild:
        # purchases table missing
        need_full_rebuild = True

    if need_full_rebuild:
        print("[DB MIGRATION] Old incompatible database schema detected. Resetting database to Phase 1 clean structure...")
        # Drop all old tables
        db.execute('PRAGMA foreign_keys = OFF')
        for tbl in ['companies', 'purchase_headers', 'purchase_serial_numbers', 'purchase_items', 'purchases', 'items', 'parties', 'users']:
            cursor.execute(f"DROP TABLE IF EXISTS {tbl}")
        db.commit()
        db.execute('PRAGMA foreign_keys = ON')

    # 1. Users table (for future authentication & user management)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT,
            role TEXT DEFAULT 'Admin',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 2. Items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL COLLATE NOCASE,
            item_type TEXT NOT NULL CHECK(item_type IN ('Panel', 'Inverter')),
            watt_capacity TEXT DEFAULT '',
            dcr TEXT NOT NULL CHECK(dcr IN ('Yes', 'No', 'Not Applicable')),
            serial_required INTEGER NOT NULL DEFAULT 1 CHECK(serial_required IN (0, 1)),
            status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(item_name, watt_capacity COLLATE NOCASE)
        );
    ''')

    # 3. Parties table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            party_name TEXT NOT NULL COLLATE NOCASE,
            party_type TEXT NOT NULL CHECK(party_type IN ('Supplier', 'Dealer', 'Customer')),
            mobile TEXT,
            gst_number TEXT,
            address TEXT,
            status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 4. Purchases table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_number TEXT NOT NULL UNIQUE,
            supplier_id INTEGER NOT NULL REFERENCES parties(id),
            invoice_number TEXT,
            do_number TEXT,
            purchase_date TEXT NOT NULL,
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 5. Purchase Items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL REFERENCES purchases(id) ON DELETE CASCADE,
            item_id INTEGER NOT NULL REFERENCES items(id),
            quantity INTEGER NOT NULL CHECK(quantity > 0)
        );
    ''')

    # 6. Purchase Serial Numbers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_serial_numbers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_item_id INTEGER NOT NULL REFERENCES purchase_items(id) ON DELETE CASCADE,
            item_id INTEGER NOT NULL REFERENCES items(id),
            serial_number TEXT NOT NULL UNIQUE COLLATE NOCASE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 7. Sales table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_number TEXT NOT NULL UNIQUE,
            sale_type TEXT NOT NULL CHECK(sale_type IN ('Customer', 'Dealer')),
            party_id INTEGER NOT NULL REFERENCES parties(id),
            address TEXT,
            invoice_number TEXT,
            sale_date TEXT NOT NULL,
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 8. Sale Items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
            item_id INTEGER NOT NULL REFERENCES items(id),
            quantity INTEGER NOT NULL CHECK(quantity > 0)
        );
    ''')

    # 9. Sale Serial Numbers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sale_serial_numbers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_item_id INTEGER NOT NULL REFERENCES sale_items(id) ON DELETE CASCADE,
            serial_number TEXT NOT NULL COLLATE NOCASE,
            purchase_serial_id INTEGER REFERENCES purchase_serial_numbers(id) ON DELETE SET NULL,
            match_status TEXT NOT NULL DEFAULT 'Not Found' CHECK(match_status IN ('Found', 'Not Found')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # Create helper indexes for speed
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchases_supplier ON purchases(supplier_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_items_pur ON purchase_items(purchase_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_items_item ON purchase_items(item_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_serials_item ON purchase_serial_numbers(item_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_serials_pur_item ON purchase_serial_numbers(purchase_item_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_serials_val ON purchase_serial_numbers(serial_number);')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_party ON sales(party_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_serials_val ON sale_serial_numbers(serial_number);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_serials_pur ON sale_serial_numbers(purchase_serial_id);')


    # 10. Customer Returns
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customer_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            return_number TEXT NOT NULL UNIQUE,
            return_date TEXT NOT NULL,
            customer_id INTEGER NOT NULL REFERENCES parties(id),
            sale_id INTEGER REFERENCES sales(id),
            invoice_number TEXT,
            item_id INTEGER NOT NULL REFERENCES items(id),
            serial_number TEXT,
            quantity INTEGER NOT NULL DEFAULT 1,
            reason TEXT,
            description TEXT,
            condition TEXT DEFAULT 'Damaged',
            action_required TEXT DEFAULT 'Replacement',
            status TEXT DEFAULT 'Returned',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 11. Stock Damages
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_damages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            damage_number TEXT NOT NULL UNIQUE,
            damage_date TEXT NOT NULL,
            item_id INTEGER NOT NULL REFERENCES items(id),
            serial_number TEXT,
            quantity INTEGER NOT NULL DEFAULT 1,
            location TEXT DEFAULT 'Godown',
            reason TEXT,
            description TEXT,
            supplier_replacement_required TEXT DEFAULT 'No',
            status TEXT DEFAULT 'Damaged in Stock',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 12. Supplier Replacements
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS supplier_replacements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            replacement_number TEXT NOT NULL UNIQUE,
            replacement_date TEXT NOT NULL,
            supplier_id INTEGER NOT NULL REFERENCES parties(id),
            item_id INTEGER NOT NULL REFERENCES items(id),
            original_serial TEXT,
            new_serial TEXT NOT NULL,
            reference_number TEXT,
            reason TEXT,
            description TEXT,
            status TEXT DEFAULT 'Completed',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 13. Customer Replacements
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customer_replacements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            replacement_number TEXT NOT NULL UNIQUE,
            replacement_date TEXT NOT NULL,
            customer_id INTEGER NOT NULL REFERENCES parties(id),
            sale_id INTEGER REFERENCES sales(id),
            item_id INTEGER NOT NULL REFERENCES items(id),
            returned_serial TEXT,
            new_serial TEXT NOT NULL,
            supplier_id INTEGER REFERENCES parties(id),
            supplier_reference TEXT,
            reason TEXT,
            description TEXT,
            status TEXT DEFAULT 'Completed',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')


    # Migration: Add serial-level attributes
    try:
        cursor.execute("SELECT watt FROM purchase_serial_numbers LIMIT 1")
    except:
        try:
            cursor.execute("ALTER TABLE purchase_serial_numbers ADD COLUMN watt TEXT DEFAULT ''")
            cursor.execute("ALTER TABLE purchase_serial_numbers ADD COLUMN inverter_model TEXT DEFAULT ''")
            cursor.execute("ALTER TABLE purchase_serial_numbers ADD COLUMN capacity TEXT DEFAULT ''")
            # Migrate existing data: copy watt_capacity from items to serials
            cursor.execute('''
                UPDATE purchase_serial_numbers SET 
                    watt = (SELECT i.watt_capacity FROM items i WHERE i.id = purchase_serial_numbers.item_id AND i.item_type = 'Panel'),
                    inverter_model = '',
                    capacity = (SELECT i.watt_capacity FROM items i WHERE i.id = purchase_serial_numbers.item_id AND i.item_type = 'Inverter')
                WHERE watt = '' OR watt IS NULL
            ''')
        except Exception as mig_err:
            print(f"Migration note: {mig_err}")

    db.commit()
    db.close()




# ----------------- COMPANY MANAGEMENT API -----------------

@app.route('/api/companies', methods=['GET'])
def list_companies():
    registry = load_registry()
    result = []
    for comp in registry['companies']:
        db_path = get_company_db_path(comp['id'])
        stats = {'purchases': 0, 'sales': 0, 'inventory': 0}
        if os.path.exists(db_path):
            try:
                db = sqlite3.connect(db_path)
                db.row_factory = sqlite3.Row
                stats['purchases'] = db.execute('SELECT COUNT(*) FROM purchases').fetchone()[0]
                stats['sales'] = db.execute('SELECT COUNT(*) FROM sales').fetchone()[0]
                # Total available panels (purchased - sold)
                try:
                    purchased = db.execute("SELECT COALESCE(SUM(pi.quantity),0) FROM purchase_items pi JOIN items i ON pi.item_id=i.id WHERE i.item_type='Panel'").fetchone()[0]
                    sold = db.execute("SELECT COALESCE(SUM(si.quantity),0) FROM sale_items si JOIN items i ON si.item_id=i.id WHERE i.item_type='Panel'").fetchone()[0]
                    stats['inventory'] = purchased - sold
                except Exception:
                    pass
                db.close()
            except Exception:
                pass
        comp_data = dict(comp)
        comp_data['stats'] = stats
        comp_data['is_active'] = (comp['id'] == ACTIVE_COMPANY_ID)
        result.append(comp_data)
    return jsonify(result)


@app.route('/api/companies', methods=['POST'])
def create_company():
    import uuid
    data = request.json or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'success': False, 'error': 'Company name is required.'}), 400
    
    company_id = str(uuid.uuid4())[:8]
    registry = load_registry()
    
    company = {
        'id': company_id,
        'name': name,
        'code': (data.get('code') or '').strip(),
        'address': (data.get('address') or '').strip(),
        'gstin': (data.get('gstin') or '').strip(),
        'contact': (data.get('contact') or '').strip(),
        'email': (data.get('email') or '').strip(),
        'status': 'Active',
        'created_at': datetime.now().isoformat(),
        'last_opened': None
    }
    registry['companies'].append(company)
    save_registry(registry)
    
    # Create empty database for this company
    db_path = get_company_db_path(company_id)
    set_active_database(company_id)
    init_db()
    
    return jsonify({'success': True, 'company': company})


@app.route('/api/companies/<company_id>', methods=['PUT'])
def update_company(company_id):
    data = request.json or {}
    registry = load_registry()
    for comp in registry['companies']:
        if comp['id'] == company_id:
            comp['name'] = (data.get('name') or comp['name']).strip()
            comp['code'] = (data.get('code') or '').strip()
            comp['address'] = (data.get('address') or '').strip()
            comp['gstin'] = (data.get('gstin') or '').strip()
            comp['contact'] = (data.get('contact') or '').strip()
            comp['email'] = (data.get('email') or '').strip()
            save_registry(registry)
            return jsonify({'success': True, 'company': comp})
    return jsonify({'success': False, 'error': 'Company not found.'}), 404


@app.route('/api/companies/<company_id>', methods=['DELETE'])
def delete_company(company_id):
    data = request.json or {}
    confirm_name = (data.get('confirm_name') or '').strip()
    
    registry = load_registry()
    target = None
    for comp in registry['companies']:
        if comp['id'] == company_id:
            target = comp
            break
    if not target:
        return jsonify({'success': False, 'error': 'Company not found.'}), 404
    
    if confirm_name.lower() != target['name'].lower():
        return jsonify({'success': False, 'error': 'Company name does not match. Deletion cancelled.'}), 400
    
    # Remove database file
    db_path = get_company_db_path(company_id)
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except Exception as e:
            return jsonify({'success': False, 'error': f'Could not delete database file: {e}'}), 500
    
    registry['companies'] = [c for c in registry['companies'] if c['id'] != company_id]
    save_registry(registry)
    
    global ACTIVE_COMPANY_ID
    if ACTIVE_COMPANY_ID == company_id:
        ACTIVE_COMPANY_ID = None
    
    return jsonify({'success': True, 'message': f"Company \'{target['name']}\' deleted successfully."})


@app.route('/api/companies/<company_id>/open', methods=['POST'])
def open_company(company_id):
    registry = load_registry()
    for comp in registry['companies']:
        if comp['id'] == company_id:
            comp['last_opened'] = datetime.now().isoformat()
            save_registry(registry)
            set_active_database(company_id)
            init_db()  # ensure schema is up to date
            return jsonify({'success': True, 'company': comp})
    return jsonify({'success': False, 'error': 'Company not found.'}), 404


@app.route('/api/companies/<company_id>/backup', methods=['POST'])
def backup_company(company_id):
    import tkinter as tk
    from tkinter import filedialog
    import threading
    
    registry = load_registry()
    target = None
    for comp in registry['companies']:
        if comp['id'] == company_id:
            target = comp
            break
    if not target:
        return jsonify({'success': False, 'error': 'Company not found.'}), 404

    db_path = get_company_db_path(company_id)
    safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', target['name'])
    
    result = {'path': None, 'error': None}
    def ask():
        try:
            root = tk.Tk()
            root.attributes("-topmost", True)
            root.withdraw()
            file_path = filedialog.asksaveasfilename(
                parent=root,
                defaultextension=".db",
                initialfile=f"{safe_name}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db",
                title=f"Backup {target['name']}",
                filetypes=[("Database Files", "*.db")]
            )
            root.destroy()
            if file_path:
                shutil.copy2(db_path, file_path)
                result['path'] = file_path
        except Exception as e:
            result['error'] = str(e)

    t = threading.Thread(target=ask)
    t.start()
    t.join()
    
    if result['error']:
        return jsonify({'success': False, 'error': result['error']}), 500
    if result['path']:
        return jsonify({'success': True, 'message': f"Backup saved to {result['path']}"})
    return jsonify({'success': False, 'error': 'Backup cancelled.'})


@app.route('/api/companies/restore', methods=['POST'])
def restore_company():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    file = request.files['file']
    if not file.filename.endswith('.db'):
        return jsonify({'success': False, 'error': 'Invalid file. Please select a .db file.'}), 400
    
    restore_mode = request.form.get('mode', 'new')  # 'new' or 'replace'
    replace_id = request.form.get('replace_id', '')
    company_name = request.form.get('company_name', 'Restored Company')
    
    import uuid
    registry = load_registry()
    
    if restore_mode == 'replace' and replace_id:
        # Replace existing company
        target = None
        for comp in registry['companies']:
            if comp['id'] == replace_id:
                target = comp
                break
        if not target:
            return jsonify({'success': False, 'error': 'Target company not found.'}), 404
        db_path = get_company_db_path(replace_id)
        file.save(db_path)
        target['last_opened'] = datetime.now().isoformat()
        save_registry(registry)
        return jsonify({'success': True, 'message': f"Company \'{target['name']}\' data replaced successfully."})
    else:
        # Restore as new company
        company_id = str(uuid.uuid4())[:8]
        db_path = get_company_db_path(company_id)
        file.save(db_path)
        
        company = {
            'id': company_id,
            'name': company_name.strip() or 'Restored Company',
            'code': '',
            'address': '',
            'gstin': '',
            'contact': '',
            'email': '',
            'status': 'Active',
            'created_at': datetime.now().isoformat(),
            'last_opened': datetime.now().isoformat()
        }
        registry['companies'].append(company)
        save_registry(registry)
        return jsonify({'success': True, 'message': f"Company \'{company['name']}\' restored successfully.", 'company': company})





@app.route('/api/serial-lookup/<serial>', methods=['GET'])
def serial_lookup(serial):
    db = get_db()
    c = db.cursor()
    c.execute('''
        SELECT psn.serial_number, psn.watt, psn.inverter_model, psn.capacity,
               psn.item_id, i.item_name, i.item_type, i.dcr,
               p.purchase_number, p.purchase_date, p.do_number,
               pa.party_name as supplier_name
        FROM purchase_serial_numbers psn
        JOIN purchase_items pi ON psn.purchase_item_id = pi.id
        JOIN purchases p ON pi.purchase_id = p.id
        JOIN items i ON psn.item_id = i.id
        JOIN parties pa ON p.supplier_id = pa.id
        WHERE psn.serial_number = ? COLLATE NOCASE
    ''', (serial,))
    row = c.fetchone()
    if not row:
        return jsonify({'found': False}), 404
    
    # Check if already sold
    c.execute("SELECT 1 FROM sale_serial_numbers WHERE serial_number = ? COLLATE NOCASE", (serial,))
    is_sold = c.fetchone() is not None
    
    # Check if damaged
    c.execute("SELECT 1 FROM stock_damages WHERE serial_number = ? COLLATE NOCASE", (serial,))
    is_damaged = c.fetchone() is not None
    
    # Check if returned
    c.execute("SELECT 1 FROM customer_returns WHERE serial_number = ? COLLATE NOCASE", (serial,))
    is_returned = c.fetchone() is not None
    
    status = 'Available'
    if is_sold: status = 'Sold'
    if is_returned: status = 'Returned'
    if is_damaged: status = 'Damaged'
    
    return jsonify({
        'found': True,
        'serial_number': row['serial_number'],
        'watt': row['watt'] or '',
        'inverter_model': row['inverter_model'] or '',
        'capacity': row['capacity'] or '',
        'item_id': row['item_id'],
        'item_name': row['item_name'],
        'item_type': row['item_type'],
        'dcr': row['dcr'],
        'purchase_number': row['purchase_number'],
        'purchase_date': row['purchase_date'],
        'do_number': row['do_number'] or '',
        'supplier_name': row['supplier_name'],
        'status': status,
        'available': status == 'Available'
    })


@app.route('/api/stock/serial-breakdown', methods=['GET'])
def serial_stock_breakdown():
    db = get_db()
    c = db.cursor()
    
    # Panel stock by watt (from serial level)
    c.execute('''
        SELECT psn.watt, 
               COUNT(*) as purchased,
               SUM(CASE WHEN ssn.id IS NOT NULL THEN 1 ELSE 0 END) as sold,
               SUM(CASE WHEN sd.id IS NOT NULL THEN 1 ELSE 0 END) as damaged,
               SUM(CASE WHEN ssn.id IS NULL AND sd.id IS NULL THEN 1 ELSE 0 END) as available
        FROM purchase_serial_numbers psn
        JOIN items i ON psn.item_id = i.id
        LEFT JOIN sale_serial_numbers ssn ON LOWER(ssn.serial_number) = LOWER(psn.serial_number)
        LEFT JOIN stock_damages sd ON LOWER(sd.serial_number) = LOWER(psn.serial_number)
        WHERE i.item_type = 'Panel' AND psn.watt != '' AND psn.watt IS NOT NULL
        GROUP BY psn.watt
        ORDER BY psn.watt
    ''')
    panels = [dict(r) for r in c.fetchall()]
    
    # Inverter stock by capacity (from serial level)
    c.execute('''
        SELECT psn.capacity, psn.inverter_model,
               COUNT(*) as purchased,
               SUM(CASE WHEN ssn.id IS NOT NULL THEN 1 ELSE 0 END) as sold,
               SUM(CASE WHEN sd.id IS NOT NULL THEN 1 ELSE 0 END) as damaged,
               SUM(CASE WHEN ssn.id IS NULL AND sd.id IS NULL THEN 1 ELSE 0 END) as available
        FROM purchase_serial_numbers psn
        JOIN items i ON psn.item_id = i.id
        LEFT JOIN sale_serial_numbers ssn ON LOWER(ssn.serial_number) = LOWER(psn.serial_number)
        LEFT JOIN stock_damages sd ON LOWER(sd.serial_number) = LOWER(psn.serial_number)
        WHERE i.item_type = 'Inverter' AND psn.capacity != '' AND psn.capacity IS NOT NULL
        GROUP BY psn.capacity, psn.inverter_model
        ORDER BY psn.capacity
    ''')
    inverters = [dict(r) for r in c.fetchall()]
    
    return jsonify({'panels': panels, 'inverters': inverters})

# ----------------- RETURNS & REPLACEMENTS API -----------------

@app.route('/api/returns/stats', methods=['GET'])
def returns_stats():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT COUNT(*) as cnt FROM customer_returns")
    cr = c.fetchone()['cnt']
    c.execute("SELECT COUNT(*) as cnt FROM stock_damages")
    sd = c.fetchone()['cnt']
    c.execute("SELECT COUNT(*) as cnt FROM supplier_replacements")
    sr = c.fetchone()['cnt']
    c.execute("SELECT COUNT(*) as cnt FROM customer_replacements")
    crp = c.fetchone()['cnt']
    return jsonify({'customer_returns': cr, 'stock_damages': sd, 'supplier_replacements': sr, 'customer_replacements': crp})

# --- Customer Returns ---
@app.route('/api/customer-returns', methods=['GET'])
def list_customer_returns():
    db = get_db()
    c = db.cursor()
    c.execute("""
        SELECT cr.*, p.party_name as customer_name, i.item_name,
               s.sale_number
        FROM customer_returns cr
        JOIN parties p ON cr.customer_id = p.id
        JOIN items i ON cr.item_id = i.id
        LEFT JOIN sales s ON cr.sale_id = s.id
        ORDER BY cr.return_date DESC
    """)
    return jsonify([dict(r) for r in c.fetchall()])

@app.route('/api/customer-returns', methods=['POST'])
def create_customer_return():
    db = get_db()
    c = db.cursor()
    data = request.json
    c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(return_number,5) AS INTEGER)),0)+1 FROM customer_returns")
    num = c.fetchone()[0]
    rn = f"RET-{num:06d}"
    c.execute("""INSERT INTO customer_returns (return_number, return_date, customer_id, sale_id, invoice_number,
                 item_id, serial_number, quantity, reason, description, condition, action_required, status)
                 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (rn, data['return_date'], data['customer_id'], data.get('sale_id'),
               data.get('invoice_number'), data['item_id'], data.get('serial_number'),
               data.get('quantity', 1), data.get('reason'), data.get('description'),
               data.get('condition', 'Damaged'), data.get('action_required', 'Replacement'), 'Returned'))
    db.commit()
    return jsonify({'success': True, 'return_number': rn})

# --- Stock Damages ---
@app.route('/api/stock-damages', methods=['GET'])
def list_stock_damages():
    db = get_db()
    c = db.cursor()
    c.execute("""
        SELECT sd.*, i.item_name
        FROM stock_damages sd
        JOIN items i ON sd.item_id = i.id
        ORDER BY sd.damage_date DESC
    """)
    return jsonify([dict(r) for r in c.fetchall()])

@app.route('/api/stock-damages', methods=['POST'])
def create_stock_damage():
    db = get_db()
    c = db.cursor()
    data = request.json
    c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(damage_number,5) AS INTEGER)),0)+1 FROM stock_damages")
    num = c.fetchone()[0]
    dn = f"DMG-{num:06d}"
    c.execute("""INSERT INTO stock_damages (damage_number, damage_date, item_id, serial_number, quantity,
                 location, reason, description, supplier_replacement_required, status)
                 VALUES (?,?,?,?,?,?,?,?,?,?)""",
              (dn, data['damage_date'], data['item_id'], data.get('serial_number'),
               data.get('quantity', 1), data.get('location', 'Godown'), data.get('reason'),
               data.get('description'), data.get('supplier_replacement_required', 'No'), 'Damaged in Stock'))
    db.commit()
    return jsonify({'success': True, 'damage_number': dn})

# --- Supplier Replacements ---
@app.route('/api/supplier-replacements', methods=['GET'])
def list_supplier_replacements():
    db = get_db()
    c = db.cursor()
    c.execute("""
        SELECT sr.*, p.party_name as supplier_name, i.item_name
        FROM supplier_replacements sr
        JOIN parties p ON sr.supplier_id = p.id
        JOIN items i ON sr.item_id = i.id
        ORDER BY sr.replacement_date DESC
    """)
    return jsonify([dict(r) for r in c.fetchall()])

@app.route('/api/supplier-replacements', methods=['POST'])
def create_supplier_replacement():
    db = get_db()
    c = db.cursor()
    data = request.json
    c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(replacement_number,5) AS INTEGER)),0)+1 FROM supplier_replacements")
    num = c.fetchone()[0]
    rn = f"SRP-{num:06d}"
    # Add new serial to purchase_serial_numbers for tracking
    if data.get('new_serial'):
        c.execute("SELECT id FROM items WHERE id=?", (data['item_id'],))
        c.execute("""INSERT OR IGNORE INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number)
                     SELECT pi.id, ?, ?
                     FROM purchase_items pi
                     JOIN purchase_serial_numbers psn ON psn.purchase_item_id = pi.id
                     WHERE psn.serial_number = ? LIMIT 1""",
                  (data['item_id'], data['new_serial'], data.get('original_serial', '')))
    c.execute("""INSERT INTO supplier_replacements (replacement_number, replacement_date, supplier_id,
                 item_id, original_serial, new_serial, reference_number, reason, description, status)
                 VALUES (?,?,?,?,?,?,?,?,?,?)""",
              (rn, data['replacement_date'], data['supplier_id'], data['item_id'],
               data.get('original_serial'), data['new_serial'], data.get('reference_number'),
               data.get('reason'), data.get('description'), 'Completed'))
    db.commit()
    return jsonify({'success': True, 'replacement_number': rn})

# --- Customer Replacements ---
@app.route('/api/customer-replacements', methods=['GET'])
def list_customer_replacements():
    db = get_db()
    c = db.cursor()
    c.execute("""
        SELECT crp.*, p.party_name as customer_name, i.item_name,
               s.sale_number, sp.party_name as supplier_name
        FROM customer_replacements crp
        JOIN parties p ON crp.customer_id = p.id
        JOIN items i ON crp.item_id = i.id
        LEFT JOIN sales s ON crp.sale_id = s.id
        LEFT JOIN parties sp ON crp.supplier_id = sp.id
        ORDER BY crp.replacement_date DESC
    """)
    return jsonify([dict(r) for r in c.fetchall()])

@app.route('/api/customer-replacements', methods=['POST'])
def create_customer_replacement():
    db = get_db()
    c = db.cursor()
    data = request.json
    c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(replacement_number,5) AS INTEGER)),0)+1 FROM customer_replacements")
    num = c.fetchone()[0]
    rn = f"CRP-{num:06d}"
    c.execute("""INSERT INTO customer_replacements (replacement_number, replacement_date, customer_id,
                 sale_id, item_id, returned_serial, new_serial, supplier_id, supplier_reference,
                 reason, description, status)
                 VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
              (rn, data['replacement_date'], data['customer_id'], data.get('sale_id'),
               data['item_id'], data.get('returned_serial'), data['new_serial'],
               data.get('supplier_id'), data.get('supplier_reference'),
               data.get('reason'), data.get('description'), 'Completed'))
    db.commit()
    return jsonify({'success': True, 'replacement_number': rn})

# --- Serial History (enhanced) ---
@app.route('/api/serial-history/<serial>', methods=['GET'])
def serial_full_history(serial):
    db = get_db()
    c = db.cursor()
    history = []
    # Purchase
    c.execute("""SELECT psn.serial_number, p.purchase_number, p.purchase_date, pa.party_name as supplier,
                        p.do_number, i.item_name
                 FROM purchase_serial_numbers psn
                 JOIN purchase_items pi ON psn.purchase_item_id = pi.id
                 JOIN purchases p ON pi.purchase_id = p.id
                 JOIN parties pa ON p.supplier_id = pa.id
                 JOIN items i ON psn.item_id = i.id
                 WHERE psn.serial_number = ? COLLATE NOCASE""", (serial,))
    row = c.fetchone()
    if row:
        history.append({'type': 'Purchase', 'ref': row['purchase_number'], 'date': row['purchase_date'],
                        'party': row['supplier'], 'detail': row['do_number'] or '', 'item': row['item_name']})
    # Sale
    c.execute("""SELECT ssn.serial_number, s.sale_number, s.sale_date, pa.party_name as customer, s.sale_type
                 FROM sale_serial_numbers ssn
                 JOIN sale_items si ON ssn.sale_item_id = si.id
                 JOIN sales s ON si.sale_id = s.id
                 JOIN parties pa ON s.party_id = pa.id
                 WHERE ssn.serial_number = ? COLLATE NOCASE""", (serial,))
    row = c.fetchone()
    if row:
        history.append({'type': 'Sale', 'ref': row['sale_number'], 'date': row['sale_date'],
                        'party': row['customer'], 'detail': row['sale_type']})
    # Customer Return
    c.execute("""SELECT cr.return_number, cr.return_date, p.party_name, cr.reason, cr.status
                 FROM customer_returns cr JOIN parties p ON cr.customer_id = p.id
                 WHERE cr.serial_number = ? COLLATE NOCASE""", (serial,))
    for r in c.fetchall():
        history.append({'type': 'Customer Return', 'ref': r['return_number'], 'date': r['return_date'],
                        'party': r['party_name'], 'detail': r['reason'] or ''})
    # Stock Damage
    c.execute("""SELECT sd.damage_number, sd.damage_date, sd.location, sd.reason, sd.status
                 FROM stock_damages sd WHERE sd.serial_number = ? COLLATE NOCASE""", (serial,))
    for r in c.fetchall():
        history.append({'type': 'Stock Damage', 'ref': r['damage_number'], 'date': r['damage_date'],
                        'party': r['location'], 'detail': r['reason'] or ''})
    # Supplier Replacement (as original)
    c.execute("""SELECT sr.replacement_number, sr.replacement_date, p.party_name, sr.new_serial, sr.reason
                 FROM supplier_replacements sr JOIN parties p ON sr.supplier_id = p.id
                 WHERE sr.original_serial = ? COLLATE NOCASE""", (serial,))
    for r in c.fetchall():
        history.append({'type': 'Supplier Replacement (Original)', 'ref': r['replacement_number'],
                        'date': r['replacement_date'], 'party': r['party_name'],
                        'detail': 'New: ' + (r['new_serial'] or '')})
    # Supplier Replacement (as new)
    c.execute("""SELECT sr.replacement_number, sr.replacement_date, p.party_name, sr.original_serial
                 FROM supplier_replacements sr JOIN parties p ON sr.supplier_id = p.id
                 WHERE sr.new_serial = ? COLLATE NOCASE""", (serial,))
    for r in c.fetchall():
        history.append({'type': 'Supplier Replacement (New)', 'ref': r['replacement_number'],
                        'date': r['replacement_date'], 'party': r['party_name'],
                        'detail': 'Replaced: ' + (r['original_serial'] or '')})
    # Customer Replacement
    c.execute("""SELECT crp.replacement_number, crp.replacement_date, p.party_name, crp.new_serial, crp.returned_serial
                 FROM customer_replacements crp JOIN parties p ON crp.customer_id = p.id
                 WHERE crp.returned_serial = ? OR crp.new_serial = ? COLLATE NOCASE""", (serial, serial))
    for r in c.fetchall():
        history.append({'type': 'Customer Replacement', 'ref': r['replacement_number'],
                        'date': r['replacement_date'], 'party': r['party_name'],
                        'detail': f"Old: {r['returned_serial']} -> New: {r['new_serial']}"})
    # Determine current status
    status = 'Available'
    c.execute("SELECT 1 FROM sale_serial_numbers WHERE serial_number=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Sold'
    c.execute("SELECT 1 FROM customer_returns WHERE serial_number=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Returned'
    c.execute("SELECT 1 FROM stock_damages WHERE serial_number=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Damaged in Stock'
    c.execute("SELECT 1 FROM supplier_replacements WHERE original_serial=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Replaced by Supplier'
    c.execute("SELECT 1 FROM customer_replacements WHERE returned_serial=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Replaced'
    c.execute("SELECT 1 FROM supplier_replacements WHERE new_serial=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Supplier Replacement'
    c.execute("SELECT 1 FROM customer_replacements WHERE new_serial=? COLLATE NOCASE", (serial,))
    if c.fetchone(): status = 'Replacement / Installed'
    return jsonify({'serial': serial, 'status': status, 'history': history})


# ----------------- REPORTS API -----------------

@app.route('/api/reports', methods=['GET'])
def generate_reports():
    db = get_db()
    cursor = db.cursor()
    
    start_date = request.args.get('from', '2000-01-01')
    end_date = request.args.get('to', '2099-12-31')
    party_id = request.args.get('party_id', 'ALL')
    trans_type = request.args.get('type', 'ALL')
    
    query = '''
    SELECT * FROM (
        SELECT 
            p.purchase_date as date, 'PURCHASE' as type, 
            pa.id as party_id, pa.party_name, pa.party_type, 
            i.item_name as item, i.item_type as item_type_group, pi.quantity as qty,
            p.id as trans_id, pi.id as line_id
        FROM purchases p
        JOIN purchase_items pi ON p.id = pi.purchase_id
        JOIN items i ON pi.item_id = i.id
        JOIN parties pa ON p.supplier_id = pa.id
        
        UNION ALL
        
        SELECT 
            s.sale_date as date, 'SALE' as type, 
            pa.id as party_id, pa.party_name, pa.party_type, 
            i.item_name as item, i.item_type as item_type_group, si.quantity as qty,
            s.id as trans_id, si.id as line_id
        FROM sales s
        JOIN sale_items si ON s.id = si.sale_id
        JOIN items i ON si.item_id = i.id
        JOIN parties pa ON s.party_id = pa.id
    ) combined
    WHERE date BETWEEN ? AND ?
    '''
    params = [start_date, end_date]
    
    if party_id != 'ALL' and party_id != '':
        query += " AND party_id = ?"
        params.append(party_id)
        
    if trans_type != 'ALL' and trans_type != '':
        query += " AND type = ?"
        params.append(trans_type)
        
    query += " ORDER BY date DESC"
    
    cursor.execute(query, params)
    rows = [dict(r) for r in cursor.fetchall()]
    
    trans_ids = set()
    panels = 0
    inverters = 0
    for r in rows:
        trans_ids.add(f"{r['type']}-{r['trans_id']}")
        if r['item_type_group'] == 'Panel':
            panels += r['qty']
        elif r['item_type_group'] == 'Inverter':
            inverters += r['qty']
            
    return jsonify({
        'ledger': rows,
        'summary': {
            'total_transactions': len(trans_ids),
            'total_panels': panels,
            'total_inverters': inverters
        }
    })

@app.route('/api/reports/serials', methods=['GET'])
def report_serials():
    db = get_db()
    cursor = db.cursor()
    trans_type = request.args.get('type')
    line_id = request.args.get('line_id')
    
    if trans_type == 'PURCHASE':
        cursor.execute("SELECT serial_number FROM purchase_item_serials WHERE purchase_item_id = ?", (line_id,))
    else:
        cursor.execute("SELECT serial_number FROM sale_item_serials WHERE sale_item_id = ?", (line_id,))
        
    serials = [dict(r) for r in cursor.fetchall()]
    return jsonify(serials)


# ----------------- MAIN PAGES -----------------

@app.route('/')
def index():
    return render_template('index.html')


# ----------------- DASHBOARD API -----------------

@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    db = get_db()
    cursor = db.cursor()

    # 1. Base counts
    cursor.execute('SELECT COUNT(*) FROM purchases')
    total_purchases = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM sales')
    total_sales = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM sales WHERE sale_type="Customer"')
    total_customer_sales = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM sales WHERE sale_type="Dealer"')
    total_dealer_sales = cursor.fetchone()[0]

    # 2. Get all active items with their metrics
    cursor.execute('''
        SELECT 
            i.id,
            i.item_name,
            i.item_type,
            i.watt_capacity,
            i.dcr,
            i.serial_required,
            COALESCE((SELECT SUM(quantity) FROM purchase_items WHERE item_id = i.id), 0) AS purchased_qty,
            COALESCE((SELECT SUM(quantity) FROM sale_items WHERE item_id = i.id), 0) AS sold_qty
        FROM items i
        WHERE i.status = 'Active'
    ''')
    items = [to_dict(r) for r in cursor.fetchall()]

    cursor.execute('''
        SELECT item_id, COUNT(*) as available_serials
        FROM purchase_serial_numbers 
        WHERE id NOT IN (
            SELECT purchase_serial_id 
            FROM sale_serial_numbers 
            WHERE purchase_serial_id IS NOT NULL
        )
        GROUP BY item_id
    ''')
    available_serials_map = {r['item_id']: r['available_serials'] for r in cursor.fetchall()}

    panel_stock = []
    inverter_stock = []
    kit_stock_map = {}

    tot_panels_avail = 0
    tot_inverters_avail = 0
    tot_kits_avail = 0
    
    tot_purchased_panels = 0
    tot_purchased_inverters = 0
    tot_sold_panels = 0
    tot_sold_inverters = 0
    tot_purchased_kits = 0
    tot_sold_kits = 0

    for it in items:
        avail = 0
        if it['serial_required']:
            avail = available_serials_map.get(it['id'], 0)
        else:
            avail = it['purchased_qty'] - it['sold_qty']

        if it['item_type'] == 'Panel':
            tot_panels_avail += avail
            tot_purchased_panels += it['purchased_qty']
            tot_sold_panels += it['sold_qty']
            panel_stock.append({
                'item_name': it['item_name'],
                'watt': it.get('watt_capacity', ''),
                'dcr': it['dcr'],
                'available': avail
            })
        elif it['item_type'] == 'Inverter':
            tot_inverters_avail += avail
            tot_purchased_inverters += it['purchased_qty']
            tot_sold_inverters += it['sold_qty']
            inverter_stock.append({
                'capacity': it['watt_capacity'],
                'available': avail
            })
            
            # Kit is purely derived from inverter!
            cap = it['watt_capacity']
            if cap not in kit_stock_map:
                kit_stock_map[cap] = {'capacity': cap, 'purchased': 0, 'sold': 0, 'available': 0}
            kit_stock_map[cap]['purchased'] += it['purchased_qty']
            kit_stock_map[cap]['sold'] += it['sold_qty']
            kit_stock_map[cap]['available'] += avail
            tot_kits_avail += avail
            tot_purchased_kits += it['purchased_qty']
            tot_sold_kits += it['sold_qty']

    kit_stock = list(kit_stock_map.values())

    # 3. Recent Activity
    cursor.execute('''
        SELECT 'Purchase' as type, purchase_number as ref_no, purchase_date as action_date, p.party_name, description, pur.created_at
        FROM purchases pur
        JOIN parties p ON pur.supplier_id = p.id
        ORDER BY pur.id DESC LIMIT 6
    ''')
    recent_purchases = [to_dict(r) for r in cursor.fetchall()]

    cursor.execute('''
        SELECT 'Sale (' || sale_type || ')' as type, sale_number as ref_no, sale_date as action_date, p.party_name, description, s.created_at
        FROM sales s
        JOIN parties p ON s.party_id = p.id
        ORDER BY s.id DESC LIMIT 6
    ''')
    recent_sales = [to_dict(r) for r in cursor.fetchall()]

    all_activity = recent_purchases + recent_sales
    all_activity.sort(key=lambda x: x['created_at'], reverse=True)
    recent_activity = all_activity[:6]

    return jsonify({
        'summary': {
            'total_panels_available': tot_panels_avail,
            'total_inverters_available': tot_inverters_avail,
            'total_kits_available': tot_kits_avail,
            'total_purchases': total_purchases,
            'total_sales': total_sales
        },
        'panel_stock': panel_stock,
        'inverter_stock': inverter_stock,
        'kit_stock': kit_stock,
        'purchase_sales_summary': {
            'purchased_entries': total_purchases,
            'purchased_panels': tot_purchased_panels,
            'purchased_inverters': tot_purchased_inverters,
            'purchased_kits': tot_purchased_kits,
            'customer_sales': total_customer_sales,
            'dealer_sales': total_dealer_sales,
            'sold_panels': tot_sold_panels,
            'sold_inverters': tot_sold_inverters,
            'sold_kits': tot_sold_kits
        },
        'recent_activity': recent_activity
    })


@app.route('/api/items', methods=['GET', 'POST'])
def manage_items():
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        active_only = request.args.get('active', '0') == '1'
        sql = '''
            SELECT i.*, 
                   (SELECT COUNT(*) FROM purchase_items pi WHERE pi.item_id = i.id) AS usage_count
            FROM items i
        '''
        if active_only:
            sql += ' WHERE i.status = "Active"'
        sql += ' ORDER BY i.item_name ASC'

        cursor.execute(sql)
        items = [to_dict(r) for r in cursor.fetchall()]
        return jsonify(items)

    elif request.method == 'POST':
        data = request.json or {}
        item_name = (data.get('item_name') or '').strip()
        item_type = (data.get('item_type') or '').strip()
        watt_capacity = (data.get('watt_capacity') or '').strip()
        dcr = (data.get('dcr') or '').strip()
        serial_required = 1 if data.get('serial_required') in (True, 1, '1', 'Yes') else 0
        status = data.get('status', 'Active')

        if not item_name:
            return jsonify({'success': False, 'error': 'Item Name is required.'}), 400
        if item_type not in ('Panel', 'Inverter'):
            return jsonify({'success': False, 'error': 'Item Type must be Panel or Inverter.'}), 400
        if not watt_capacity:
            return jsonify({'success': False, 'error': 'Watt / Capacity is required.'}), 400
        if dcr not in ('Yes', 'No', 'Not Applicable'):
            return jsonify({'success': False, 'error': 'DCR must be Yes, No, or Not Applicable.'}), 400
        if status not in ('Active', 'Inactive'):
            status = 'Active'

        try:
            cursor.execute('''
                INSERT INTO items (item_name, item_type, watt_capacity, dcr, serial_required, status)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (item_name, item_type, watt_capacity, dcr, serial_required, status))
            db.commit()
            auto_match_sale_serials(db)
            return jsonify({'success': True, 'id': cursor.lastrowid})
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'error': f"An item with name '{item_name}' and capacity '{watt_capacity}' already exists."}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/items/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def item_detail(id):
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        cursor.execute('SELECT * FROM items WHERE id = ?', (id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'error': 'Item not found'}), 404
        return jsonify(to_dict(row))

    elif request.method == 'PUT':
        data = request.json or {}
        item_name = (data.get('item_name') or '').strip()
        item_type = (data.get('item_type') or '').strip()
        watt_capacity = (data.get('watt_capacity') or '').strip()
        dcr = (data.get('dcr') or '').strip()
        serial_required = 1 if data.get('serial_required') in (True, 1, '1', 'Yes') else 0
        status = data.get('status', 'Active')

        if not item_name:
            return jsonify({'success': False, 'error': 'Item Name is required.'}), 400
        if item_type not in ('Panel', 'Inverter'):
            return jsonify({'success': False, 'error': 'Item Type must be Panel or Inverter.'}), 400
        if not watt_capacity:
            return jsonify({'success': False, 'error': 'Watt / Capacity is required.'}), 400
        if dcr not in ('Yes', 'No', 'Not Applicable'):
            return jsonify({'success': False, 'error': 'DCR must be Yes, No, or Not Applicable.'}), 400

        try:
            cursor.execute('''
                UPDATE items 
                SET item_name = ?, item_type = ?, watt_capacity = ?, dcr = ?, serial_required = ?, status = ?
                WHERE id = ?
            ''', (item_name, item_type, watt_capacity, dcr, serial_required, status, id))
            db.commit()
            auto_match_sale_serials(db)
            return jsonify({'success': True})
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'error': f"Item name '{item_name}' with capacity '{watt_capacity}' already exists."}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    elif request.method == 'DELETE':
        # Check if item is used in purchases
        cursor.execute('SELECT COUNT(*) FROM purchase_items WHERE item_id = ?', (id,))
        usage_count = cursor.fetchone()[0]
        if usage_count > 0:
            return jsonify({
                'success': False,
                'error': f'Cannot delete this item because it is referenced in {usage_count} purchase entry/entries. Please mark it as Inactive instead.'
            }), 400

        cursor.execute('DELETE FROM items WHERE id = ?', (id,))
        db.commit()
        return jsonify({'success': True})


# ----------------- PARTY MASTER API -----------------

@app.route('/api/parties', methods=['GET', 'POST'])
def manage_parties():
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        party_type = request.args.get('type')
        active_only = request.args.get('active', '0') == '1'

        sql = '''
            SELECT p.*,
                   (SELECT COUNT(*) FROM purchases pur WHERE pur.supplier_id = p.id) AS usage_count
            FROM parties p
            WHERE 1=1
        '''
        params = []
        if party_type:
            sql += ' AND p.party_type = ?'
            params.append(party_type)
        if active_only:
            sql += ' AND p.status = "Active"'

        sql += ' ORDER BY p.party_name ASC'
        cursor.execute(sql, params)
        parties = [to_dict(r) for r in cursor.fetchall()]
        return jsonify(parties)

    elif request.method == 'POST':
        data = request.json or {}
        party_name = (data.get('party_name') or '').strip()
        party_type = (data.get('party_type') or '').strip()
        mobile = (data.get('mobile') or '').strip()
        gst_number = (data.get('gst_number') or '').strip().upper()
        address = (data.get('address') or '').strip()
        status = data.get('status', 'Active')

        if not party_name:
            return jsonify({'success': False, 'error': 'Party Name is required.'}), 400
        if party_type not in ('Supplier', 'Dealer', 'Customer'):
            return jsonify({'success': False, 'error': 'Party Type must be Supplier, Dealer, or Customer.'}), 400
        if status not in ('Active', 'Inactive'):
            status = 'Active'

        try:
            cursor.execute('''
                INSERT INTO parties (party_name, party_type, mobile, gst_number, address, status)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (party_name, party_type, mobile, gst_number, address, status))
            db.commit()
            auto_match_sale_serials(db)
            return jsonify({'success': True, 'id': cursor.lastrowid})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/parties/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def party_detail(id):
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        cursor.execute('SELECT * FROM parties WHERE id = ?', (id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'error': 'Party not found'}), 404
        return jsonify(to_dict(row))

    elif request.method == 'PUT':
        data = request.json or {}
        party_name = (data.get('party_name') or '').strip()
        party_type = (data.get('party_type') or '').strip()
        mobile = (data.get('mobile') or '').strip()
        gst_number = (data.get('gst_number') or '').strip().upper()
        address = (data.get('address') or '').strip()
        status = data.get('status', 'Active')

        if not party_name:
            return jsonify({'success': False, 'error': 'Party Name is required.'}), 400
        if party_type not in ('Supplier', 'Dealer', 'Customer'):
            return jsonify({'success': False, 'error': 'Party Type must be Supplier, Dealer, or Customer.'}), 400

        try:
            cursor.execute('''
                UPDATE parties 
                SET party_name = ?, party_type = ?, mobile = ?, gst_number = ?, address = ?, status = ?
                WHERE id = ?
            ''', (party_name, party_type, mobile, gst_number, address, status, id))
            db.commit()
            auto_match_sale_serials(db)
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    elif request.method == 'DELETE':
        # Check if party is used in purchases
        cursor.execute('SELECT COUNT(*) FROM purchases WHERE supplier_id = ?', (id,))
        usage_count = cursor.fetchone()[0]
        if usage_count > 0:
            return jsonify({
                'success': False,
                'error': f'Cannot delete this party because it is linked to {usage_count} purchase(s). Please mark as Inactive instead.'
            }), 400

        cursor.execute('DELETE FROM parties WHERE id = ?', (id,))
        db.commit()
        return jsonify({'success': True})


# ----------------- PURCHASE API -----------------

@app.route('/api/purchases/next_number', methods=['GET'])
def get_next_number():
    db = get_db()
    next_num = get_next_purchase_number(db)
    return jsonify({'next_purchase_number': next_num})


@app.route('/api/purchases', methods=['GET', 'POST'])
def manage_purchases():
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        search = (request.args.get('search') or '').strip()

        sql = '''
            SELECT 
                p.id,
                p.purchase_number,
                p.purchase_date,
                p.invoice_number,
                p.do_number,
                p.description,
                p.created_at,
                party.id AS supplier_id,
                party.party_name AS supplier_name,
                COUNT(DISTINCT pi.id) AS total_items,
                COALESCE(SUM(pi.quantity), 0) AS total_quantity
            FROM purchases p
            JOIN parties party ON p.supplier_id = party.id
            LEFT JOIN purchase_items pi ON p.id = pi.purchase_id
            WHERE 1=1
        '''
        params = []
        if search:
            sql += ''' AND (
                p.purchase_number LIKE ? OR
                party.party_name LIKE ? OR
                p.invoice_number LIKE ? OR
                p.do_number LIKE ? OR
                p.description LIKE ?
            )'''
            search_param = f"%{search}%"
            params.extend([search_param, search_param, search_param, search_param, search_param])

        sql += ' GROUP BY p.id ORDER BY p.id DESC'

        cursor.execute(sql, params)
        rows = cursor.fetchall()
        result = []
        for r in rows:
            d = to_dict(r)
            d['formatted_date'] = format_indian_date(d['purchase_date'])
            result.append(d)
        return jsonify(result)

    elif request.method == 'POST':
        data = request.json or {}

        supplier_id = data.get('supplier_id')
        purchase_date = (data.get('purchase_date') or '').strip()
        invoice_number = (data.get('invoice_number') or '').strip()
        do_number = (data.get('do_number') or '').strip()
        description = (data.get('description') or '').strip()
        items = data.get('items') or []

        is_opening_stock = data.get('is_opening_stock', False)

        # 1. Validation: Supplier is required (or handle opening stock)
        if is_opening_stock and not supplier_id:
            # Create or find a generic "Opening Stock" supplier
            cursor.execute("SELECT id FROM parties WHERE party_name = 'Opening Stock' AND party_type = 'Supplier'")
            os_supplier = cursor.fetchone()
            if os_supplier:
                supplier_id = os_supplier['id']
            else:
                cursor.execute("INSERT INTO parties (party_name, party_type, mobile, gst_number, address) VALUES (?, ?, ?, ?, ?)",
                               ('Opening Stock', 'Supplier', '', '', 'System Generated'))
                supplier_id = cursor.lastrowid
        else:
            if not supplier_id:
                return jsonify({'success': False, 'error': 'Supplier is required.'}), 400

            cursor.execute('SELECT id, party_name FROM parties WHERE id = ?', (supplier_id,))
            supplier_row = cursor.fetchone()
            if not supplier_row:
                return jsonify({'success': False, 'error': 'Selected Supplier does not exist.'}), 400

        # 2. Validation: Purchase date is required
        if not purchase_date:
            return jsonify({'success': False, 'error': 'Purchase date is required.'}), 400

        # 3. Validation: At least one item is required
        if not items or len(items) == 0:
            return jsonify({'success': False, 'error': 'At least one item is required.'}), 400

        # Process and validate all items before inserting
        parsed_items = []
        all_entered_serials_set = set()

        for idx, it in enumerate(items, 1):
            item_id = it.get('item_id')
            if not item_id:
                return jsonify({'success': False, 'error': f'Item is required for row #{idx}.'}), 400

            cursor.execute('SELECT * FROM items WHERE id = ?', (item_id,))
            item_row = cursor.fetchone()
            if not item_row:
                return jsonify({'success': False, 'error': f'Item in row #{idx} does not exist.'}), 400

            # 4. Validation: Quantity must be greater than zero
            try:
                quantity = int(it.get('quantity', 0))
            except (ValueError, TypeError):
                quantity = 0

            if quantity <= 0:
                return jsonify({'success': False, 'error': f"Quantity must be greater than zero for item '{item_row['item_name']}'."}), 400

            # Clean and parse serial numbers if serial tracking is required
            raw_serials_input = it.get('serial_numbers') or []
            if isinstance(raw_serials_input, str):
                serials = [s.strip() for s in raw_serials_input.split('\n') if s.strip()]
            elif isinstance(raw_serials_input, list):
                # Each element can be a dict {serial, watt, ...} or a plain string
                serials = []
                for s in raw_serials_input:
                    if isinstance(s, dict):
                        sn = str(s.get('serial', '')).strip()
                    else:
                        sn = str(s).strip()
                    if sn:
                        serials.append(sn)
            else:
                serials = []

            serial_required = bool(item_row['serial_required'])

            if serial_required:
                # Validation: Serial number count must equal quantity
                if len(serials) != quantity:
                    return jsonify({
                        'success': False,
                        'error': f"{quantity} serial numbers are required. Only {len(serials)} entered."
                    }), 400

                # Validation: Duplicate serial numbers must not be allowed within purchase
                item_serials_seen = set()
                dups_in_row = []
                for s in serials:
                    s_lower = s.lower()
                    if s_lower in item_serials_seen or s_lower in all_entered_serials_set:
                        dups_in_row.append(s)
                    item_serials_seen.add(s_lower)
                    all_entered_serials_set.add(s_lower)

                if dups_in_row:
                    return jsonify({
                        'success': False,
                        'error': f"Duplicate serial number(s) found in purchase: {', '.join(dups_in_row)}"
                    }), 400

                # Check if any serial number already exists in the database
                placeholders = ','.join(['?'] * len(serials))
                cursor.execute(f'''
                    SELECT serial_number FROM purchase_serial_numbers 
                    WHERE LOWER(serial_number) IN ({placeholders})
                ''', [s.lower() for s in serials])
                existing_match = cursor.fetchone()
                if existing_match:
                    return jsonify({
                        'success': False,
                        'error': f"Serial number '{existing_match['serial_number']}' already exists in the database."
                    }), 400

            # Build serial_data: always use the original input (dicts with watt/model kept intact)
            serial_data = []
            if serial_required:
                raw_serials_input2 = it.get('serial_numbers', [])
                if raw_serials_input2 and isinstance(raw_serials_input2[0], dict):
                    serial_data = raw_serials_input2  # list of {serial, watt, inverter_model, capacity}
                else:
                    serial_data = serials  # plain string list for backward compat

            parsed_items.append({
                'item_id': item_id,
                'quantity': quantity,
                'serial_required': serial_required,
                'serials': serial_data
            })

        # Save purchase in transaction
        try:
            purchase_number = get_next_purchase_number(db)
            cursor.execute('''
                INSERT INTO purchases (purchase_number, supplier_id, invoice_number, do_number, purchase_date, description)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (purchase_number, supplier_id, invoice_number, do_number, purchase_date, description))
            purchase_id = cursor.lastrowid

            for p_item in parsed_items:
                cursor.execute('''
                    INSERT INTO purchase_items (purchase_id, item_id, quantity)
                    VALUES (?, ?, ?)
                ''', (purchase_id, p_item['item_id'], p_item['quantity']))
                purchase_item_id = cursor.lastrowid

                if p_item['serial_required'] and p_item['serials']:
                    for sn_data in p_item['serials']:
                        if isinstance(sn_data, dict):
                            cursor.execute('''
                                INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number, watt, inverter_model, capacity)
                                VALUES (?, ?, ?, ?, ?, ?)
                            ''', (purchase_item_id, p_item['item_id'], sn_data['serial'],
                                   sn_data.get('watt', ''), sn_data.get('inverter_model', ''), sn_data.get('capacity', '')))
                        else:
                            cursor.execute('''
                                INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number)
                                VALUES (?, ?, ?)
                            ''', (purchase_item_id, p_item['item_id'], sn_data))

            db.commit()
            auto_match_sale_serials(db)
            return jsonify({
                'success': True,
                'purchase_id': purchase_id,
                'purchase_number': purchase_number,
                'message': f"Purchase {purchase_number} saved successfully."
            })
        except Exception as e:
            db.rollback()
            return jsonify({'success': False, 'error': f"Database error: {str(e)}"}), 500


@app.route('/api/purchases/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def purchase_detail(id):
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        cursor.execute('''
            SELECT 
                p.*,
                party.party_name AS supplier_name,
                party.mobile AS supplier_mobile,
                party.gst_number AS supplier_gst,
                party.address AS supplier_address
            FROM purchases p
            JOIN parties party ON p.supplier_id = party.id
            WHERE p.id = ?
        ''', (id,))
        pur_row = cursor.fetchone()
        if not pur_row:
            return jsonify({'error': 'Purchase not found'}), 404

        purchase = to_dict(pur_row)
        purchase['formatted_date'] = format_indian_date(purchase['purchase_date'])

        # Fetch items
        cursor.execute('''
            SELECT 
                pi.id AS purchase_item_id,
                pi.purchase_id,
                pi.item_id,
                pi.quantity,
                i.item_name,
                i.item_type,
                i.watt_capacity,
                i.dcr,
                i.serial_required,
                (SELECT COUNT(*) FROM purchase_serial_numbers psn WHERE psn.purchase_item_id = pi.id) AS serial_count
            FROM purchase_items pi
            JOIN items i ON pi.item_id = i.id
            WHERE pi.purchase_id = ?
            ORDER BY pi.id ASC
        ''', (id,))
        items_rows = cursor.fetchall()
        items = []
        total_qty = 0
        for ir in items_rows:
            it_dict = to_dict(ir)
            total_qty += it_dict['quantity']
            # Also fetch serial numbers for this purchase_item
            cursor.execute('''
                SELECT serial_number, watt, inverter_model, capacity FROM purchase_serial_numbers
                WHERE purchase_item_id = ?
                ORDER BY id ASC
            ''', (it_dict['purchase_item_id'],))
            it_dict['serial_numbers'] = [r['serial_number'] for r in cursor.fetchall()]
            items.append(it_dict)

        purchase['items'] = items
        purchase['total_items'] = len(items)
        purchase['total_quantity'] = total_qty

        return jsonify(purchase)

    elif request.method == 'PUT':
        data = request.json or {}

        supplier_id = data.get('supplier_id')
        purchase_date = (data.get('purchase_date') or '').strip()
        invoice_number = (data.get('invoice_number') or '').strip()
        do_number = (data.get('do_number') or '').strip()
        description = (data.get('description') or '').strip()
        items = data.get('items') or []

        is_opening_stock = data.get('is_opening_stock', False)
        # Validation
        if is_opening_stock and not supplier_id:
            # Create or find a generic "Opening Stock" supplier
            cursor.execute("SELECT id FROM parties WHERE party_name = 'Opening Stock' AND party_type = 'Supplier'")
            os_supplier = cursor.fetchone()
            if os_supplier:
                supplier_id = os_supplier['id']
            else:
                cursor.execute("INSERT INTO parties (party_name, party_type, mobile, gst_number, address) VALUES (?, ?, ?, ?, ?)",
                               ('Opening Stock', 'Supplier', '', '', 'System Generated'))
                supplier_id = cursor.lastrowid
        else:
            if not supplier_id:
                return jsonify({'success': False, 'error': 'Supplier is required.'}), 400

            cursor.execute('SELECT id FROM parties WHERE id = ?', (supplier_id,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'error': 'Selected Supplier does not exist.'}), 400

        if not purchase_date:
            return jsonify({'success': False, 'error': 'Purchase date is required.'}), 400

        if not items or len(items) == 0:
            return jsonify({'success': False, 'error': 'At least one item is required.'}), 400

        # Collect all existing serial IDs belonging to THIS purchase (so we can exclude them from duplicate checks)
        cursor.execute('''
            SELECT psn.serial_number FROM purchase_serial_numbers psn
            JOIN purchase_items pi ON psn.purchase_item_id = pi.id
            WHERE pi.purchase_id = ?
        ''', (id,))
        own_serials_set = {r['serial_number'].lower() for r in cursor.fetchall()}

        parsed_items = []
        all_entered_serials_set = set()

        for idx, it in enumerate(items, 1):
            item_id = it.get('item_id')
            if not item_id:
                return jsonify({'success': False, 'error': f'Item is required for row #{idx}.'}), 400

            cursor.execute('SELECT * FROM items WHERE id = ?', (item_id,))
            item_row = cursor.fetchone()
            if not item_row:
                return jsonify({'success': False, 'error': f'Item in row #{idx} does not exist.'}), 400

            try:
                quantity = int(it.get('quantity', 0))
            except (ValueError, TypeError):
                quantity = 0
            if quantity <= 0:
                return jsonify({'success': False, 'error': f"Quantity must be greater than zero for item '{item_row['item_name']}'."}), 400

            raw_serials_input = it.get('serial_numbers') or []
            if isinstance(raw_serials_input, str):
                serials = [s.strip() for s in raw_serials_input.split('\n') if s.strip()]
            elif isinstance(raw_serials_input, list):
                serials = []
                for s in raw_serials_input:
                    if isinstance(s, dict):
                        sn = str(s.get('serial', '')).strip()
                    else:
                        sn = str(s).strip()
                    if sn:
                        serials.append(sn)
            else:
                serials = []

            serial_required = bool(item_row['serial_required'])

            if serial_required:
                if len(serials) != quantity:
                    return jsonify({
                        'success': False,
                        'error': f"{quantity} serial numbers are required. Only {len(serials)} entered."
                    }), 400

                item_serials_seen = set()
                dups_in_row = []
                for s in serials:
                    s_lower = s.lower()
                    if s_lower in item_serials_seen or s_lower in all_entered_serials_set:
                        dups_in_row.append(s)
                    item_serials_seen.add(s_lower)
                    all_entered_serials_set.add(s_lower)

                if dups_in_row:
                    return jsonify({
                        'success': False,
                        'error': f"Duplicate serial number(s) found in purchase: {', '.join(dups_in_row)}"
                    }), 400

                # Check DB for duplicates, EXCLUDING serials that already belong to this purchase
                new_serials_to_check = [s for s in serials if s.lower() not in own_serials_set]
                if new_serials_to_check:
                    placeholders = ','.join(['?'] * len(new_serials_to_check))
                    cursor.execute(f'''
                        SELECT serial_number FROM purchase_serial_numbers 
                        WHERE LOWER(serial_number) IN ({placeholders})
                    ''', [s.lower() for s in new_serials_to_check])
                    existing_match = cursor.fetchone()
                    if existing_match:
                        return jsonify({
                            'success': False,
                            'error': f"Serial number '{existing_match['serial_number']}' already exists in another purchase."
                        }), 400

            # Build serial_data: always use the original input (dicts with watt/model kept intact)
            serial_data = []
            if serial_required:
                raw_serials_input2 = it.get('serial_numbers', [])
                if raw_serials_input2 and isinstance(raw_serials_input2[0], dict):
                    serial_data = raw_serials_input2
                else:
                    serial_data = serials  # plain string list for backward compat

            parsed_items.append({
                'item_id': item_id,
                'quantity': quantity,
                'serial_required': serial_required,
                'serials': serial_data
            })

        # Update in transaction: delete old items/serials, re-insert
        try:
            # Delete old serial numbers and purchase items for this purchase
            cursor.execute('''
                DELETE FROM purchase_serial_numbers WHERE purchase_item_id IN (
                    SELECT id FROM purchase_items WHERE purchase_id = ?
                )
            ''', (id,))
            cursor.execute('DELETE FROM purchase_items WHERE purchase_id = ?', (id,))

            # Update purchase header
            cursor.execute('''
                UPDATE purchases 
                SET supplier_id = ?, invoice_number = ?, do_number = ?, purchase_date = ?, description = ?
                WHERE id = ?
            ''', (supplier_id, invoice_number, do_number, purchase_date, description, id))

            # Re-insert items and serials
            for p_item in parsed_items:
                cursor.execute('''
                    INSERT INTO purchase_items (purchase_id, item_id, quantity)
                    VALUES (?, ?, ?)
                ''', (id, p_item['item_id'], p_item['quantity']))
                purchase_item_id = cursor.lastrowid

                if p_item['serial_required'] and p_item['serials']:
                    for sn_data in p_item['serials']:
                        if isinstance(sn_data, dict):
                            cursor.execute('''
                                INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number, watt, inverter_model, capacity)
                                VALUES (?, ?, ?, ?, ?, ?)
                            ''', (purchase_item_id, p_item['item_id'], sn_data['serial'],
                                   sn_data.get('watt', ''), sn_data.get('inverter_model', ''), sn_data.get('capacity', '')))
                        else:
                            cursor.execute('''
                                INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number)
                                VALUES (?, ?, ?)
                            ''', (purchase_item_id, p_item['item_id'], sn_data))

            db.commit()
            auto_match_sale_serials(db)

            cursor.execute('SELECT purchase_number FROM purchases WHERE id = ?', (id,))
            pur_num = cursor.fetchone()['purchase_number']
            return jsonify({
                'success': True,
                'purchase_id': id,
                'purchase_number': pur_num,
                'message': f"Purchase {pur_num} updated successfully."
            })
        except Exception as e:
            db.rollback()
            return jsonify({'success': False, 'error': f"Database error: {str(e)}"}), 500

    elif request.method == 'DELETE':
        try:
            # Delete serial numbers first, then items, then the purchase
            cursor.execute('''
                DELETE FROM purchase_serial_numbers WHERE purchase_item_id IN (
                    SELECT id FROM purchase_items WHERE purchase_id = ?
                )
            ''', (id,))
            cursor.execute('DELETE FROM purchase_items WHERE purchase_id = ?', (id,))
            cursor.execute('DELETE FROM purchases WHERE id = ?', (id,))
            db.commit()
            auto_match_sale_serials(db)
            return jsonify({'success': True, 'message': 'Purchase deleted successfully.'})
        except Exception as e:
            db.rollback()
            return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/purchases/<int:id>/items/<int:item_id>/serials', methods=['GET'])
def get_purchase_item_serials(id, item_id):
    db = get_db()
    cursor = db.cursor()

    q = (request.args.get('q') or '').strip().lower()

    sql = '''
        SELECT psn.id, psn.serial_number, psn.created_at
        FROM purchase_serial_numbers psn
        JOIN purchase_items pi ON psn.purchase_item_id = pi.id
        WHERE pi.purchase_id = ? AND pi.item_id = ?
    '''
    params = [id, item_id]
    if q:
        sql += ' AND LOWER(psn.serial_number) LIKE ?'
        params.append(f"%{q}%")

    sql += ' ORDER BY psn.id ASC'

    cursor.execute(sql, params)
    serials = [to_dict(r) for r in cursor.fetchall()]
    return jsonify(serials)


@app.route('/api/check_serials', methods=['POST'])
def check_serials_bulk():
    """Bulk check whether serial numbers already exist in the database."""
    db = get_db()
    cursor = db.cursor()

    data = request.json or {}
    serials = data.get('serials', [])
    if not serials:
        return jsonify({'existing': []})

    clean_serials = list({s.strip() for s in serials if s.strip()})
    if not clean_serials:
        return jsonify({'existing': []})

    placeholders = ','.join(['?'] * len(clean_serials))
    cursor.execute(f'''
        SELECT serial_number FROM purchase_serial_numbers
        WHERE LOWER(serial_number) IN ({placeholders})
    ''', [s.lower() for s in clean_serials])

    existing = [r['serial_number'] for r in cursor.fetchall()]
    return jsonify({'existing': existing})



def get_next_sale_number(db):
    cursor = db.cursor()
    cursor.execute('SELECT sale_number FROM sales ORDER BY id DESC LIMIT 1')
    row = cursor.fetchone()
    if row and row['sale_number']:
        last_num = row['sale_number']
        import re
        match = re.search(r'(\d+)', last_num)
        if match:
            next_val = int(match.group(1)) + 1
            return f"SAL-{next_val:06d}"
    cursor.execute('SELECT COUNT(*) FROM sales')
    count = cursor.fetchone()[0]
    return f"SAL-{count + 1:06d}"

def auto_match_sale_serials(db):
    cursor = db.cursor()
    cursor.execute('''
        SELECT ssn.id AS sale_serial_id, psn.id AS purchase_serial_id
        FROM sale_serial_numbers ssn
        JOIN purchase_serial_numbers psn ON LOWER(ssn.serial_number) = LOWER(psn.serial_number)
        WHERE ssn.match_status = 'Not Found'
    ''')
    matches = cursor.fetchall()
    for m in matches:
        cursor.execute('''
            UPDATE sale_serial_numbers
            SET match_status = 'Found', purchase_serial_id = ?
            WHERE id = ?
        ''', (m['purchase_serial_id'], m['sale_serial_id']))
    if matches:
        db.commit()

# ----------------- SALES API -----------------

@app.route('/api/sales/next_number', methods=['GET'])
def get_next_s_number():
    db = get_db()
    next_num = get_next_sale_number(db)
    return jsonify({'next_number': next_num})

@app.route('/api/serials/validate', methods=['POST'])
def validate_serials():
    db = get_db()
    cursor = db.cursor()
    data = request.json or {}
    serials = data.get('serials', [])
    
    results = []
    
    if not serials:
        return jsonify({'results': results})
        
    for s in serials:
        s = s.strip()
        if not s: continue
        
        # Check if already sold
        cursor.execute('''
            SELECT s.sale_number, p.party_name 
            FROM sale_serial_numbers ssn
            JOIN sale_items si ON ssn.sale_item_id = si.id
            JOIN sales s ON si.sale_id = s.id
            JOIN parties p ON s.party_id = p.id
            WHERE LOWER(ssn.serial_number) = LOWER(?)
        ''', (s,))
        sold_row = cursor.fetchone()
        
        if sold_row:
            results.append({
                'serial_number': s,
                'status': 'Sold',
                'error': f"Already sold in {sold_row['sale_number']} to {sold_row['party_name']}"
            })
            continue
            
        # Check if purchased
        cursor.execute('''
            SELECT p.do_number, p.purchase_number, p.purchase_date, party.party_name 
            FROM purchase_serial_numbers psn
            JOIN purchase_items pi ON psn.purchase_item_id = pi.id
            JOIN purchases p ON pi.purchase_id = p.id
            JOIN parties party ON p.supplier_id = party.id
            WHERE LOWER(psn.serial_number) = LOWER(?)
        ''', (s,))
        pur_row = cursor.fetchone()
        
        if pur_row:
            results.append({
                'serial_number': s,
                'status': 'Found',
                'do_number': pur_row['do_number'] or '-',
                'purchase_number': pur_row['purchase_number'],
                'purchase_date': format_indian_date(pur_row['purchase_date']),
                'supplier_name': pur_row['party_name']
            })
        else:
            results.append({
                'serial_number': s,
                'status': 'Not Found',
                'do_number': '-'
            })
            
    return jsonify({'results': results})

@app.route('/api/sales', methods=['GET', 'POST'])
def sales_api():
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        q = (request.args.get('q') or '').strip().lower()
        sql = '''
            SELECT 
                s.*,
                p.party_name,
                (SELECT SUM(quantity) FROM sale_items WHERE sale_id = s.id) AS total_quantity,
                (SELECT COUNT(*) FROM sale_items WHERE sale_id = s.id) AS total_items
            FROM sales s
            JOIN parties p ON s.party_id = p.id
        '''
        params = []
        if q:
            sql += ' WHERE LOWER(s.sale_number) LIKE ? OR LOWER(p.party_name) LIKE ? OR LOWER(s.invoice_number) LIKE ?'
            params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
        sql += ' ORDER BY s.id DESC'

        cursor.execute(sql, params)
        sales_list = []
        for r in cursor.fetchall():
            d = to_dict(r)
            d['formatted_date'] = format_indian_date(d['sale_date'])
            sales_list.append(d)
        return jsonify(sales_list)

    elif request.method == 'POST':
        data = request.json or {}

        sale_type = data.get('sale_type')
        party_id = data.get('party_id')
        sale_date = (data.get('sale_date') or '').strip()
        invoice_number = (data.get('invoice_number') or '').strip()
        address = (data.get('address') or '').strip()
        description = (data.get('description') or '').strip()
        items = data.get('items') or []

        if not sale_type or sale_type not in ('Customer', 'Dealer'):
            return jsonify({'success': False, 'error': 'Invalid Sale Type.'}), 400
        if not party_id:
            return jsonify({'success': False, 'error': f'{sale_type} is required.'}), 400
        if not sale_date:
            return jsonify({'success': False, 'error': 'Sale date is required.'}), 400
        if not items:
            return jsonify({'success': False, 'error': 'At least one item is required.'}), 400

        parsed_items = []
        for idx, it in enumerate(items, 1):
            item_id = it.get('item_id')
            if not item_id:
                return jsonify({'success': False, 'error': f'Item is required for row #{idx}.'}), 400
            
            cursor.execute('SELECT * FROM items WHERE id = ?', (item_id,))
            item_row = cursor.fetchone()
            if not item_row:
                return jsonify({'success': False, 'error': f'Item in row #{idx} does not exist.'}), 400
                
            qty = int(it.get('quantity') or 0)
            if qty <= 0:
                return jsonify({'success': False, 'error': f'Quantity must be > 0 for {item_row["item_name"]}.'}), 400
                
            serial_required = bool(item_row['serial_required'])
            serials = it.get('serial_numbers') or []
            
            if serial_required:
                if len(serials) != qty:
                    return jsonify({'success': False, 'error': f"{qty} serial numbers required for {item_row['item_name']}, {len(serials)} entered."}), 400
                    
            parsed_items.append({
                'item_id': item_id,
                'quantity': qty,
                'serial_required': serial_required,
                'serials': serials
            })

        try:
            sale_number = get_next_sale_number(db)
            cursor.execute('''
                INSERT INTO sales (sale_number, sale_type, party_id, address, invoice_number, sale_date, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (sale_number, sale_type, party_id, address, invoice_number, sale_date, description))
            sale_id = cursor.lastrowid

            for p_item in parsed_items:
                cursor.execute('''
                    INSERT INTO sale_items (sale_id, item_id, quantity)
                    VALUES (?, ?, ?)
                ''', (sale_id, p_item['item_id'], p_item['quantity']))
                sale_item_id = cursor.lastrowid
                
                if p_item['serial_required'] and p_item['serials']:
                    for sn in p_item['serials']:
                        # lookup purchase
                        cursor.execute('SELECT id FROM purchase_serial_numbers WHERE LOWER(serial_number) = LOWER(?)', (sn,))
                        p_row = cursor.fetchone()
                        ps_id = p_row['id'] if p_row else None
                        status = 'Found' if ps_id else 'Not Found'
                        cursor.execute('''
                            INSERT INTO sale_serial_numbers (sale_item_id, serial_number, purchase_serial_id, match_status)
                            VALUES (?, ?, ?, ?)
                        ''', (sale_item_id, sn, ps_id, status))

            db.commit()
            return jsonify({
                'success': True,
                'sale_id': sale_id,
                'sale_number': sale_number,
                'message': f"Sale {sale_number} saved successfully."
            })
        except Exception as e:
            db.rollback()
            return jsonify({'success': False, 'error': f"Database error: {str(e)}"}), 500

@app.route('/api/sales/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def sale_detail(id):
    db = get_db()
    cursor = db.cursor()

    if request.method == 'GET':
        cursor.execute('''
            SELECT 
                s.*,
                p.party_name AS party_name,
                p.mobile AS party_mobile,
                p.gst_number AS party_gst
            FROM sales s
            JOIN parties p ON s.party_id = p.id
            WHERE s.id = ?
        ''', (id,))
        s_row = cursor.fetchone()
        if not s_row:
            return jsonify({'error': 'Sale not found'}), 404

        sale = to_dict(s_row)
        sale['formatted_date'] = format_indian_date(sale['sale_date'])

        cursor.execute('''
            SELECT 
                si.id AS sale_item_id,
                si.item_id,
                si.quantity,
                i.item_name,
                i.item_type,
                i.watt_capacity,
                i.dcr,
                i.serial_required
            FROM sale_items si
            JOIN items i ON si.item_id = i.id
            WHERE si.sale_id = ?
            ORDER BY si.id ASC
        ''', (id,))
        items_rows = cursor.fetchall()
        items = []
        total_qty = 0
        for ir in items_rows:
            it_dict = to_dict(ir)
            total_qty += it_dict['quantity']
            
            cursor.execute('''
                SELECT serial_number, match_status
                FROM sale_serial_numbers
                WHERE sale_item_id = ?
            ''', (it_dict['sale_item_id'],))
            serials = [to_dict(sr) for sr in cursor.fetchall()]
            
            it_dict['serials'] = serials
            # raw text
            it_dict['raw_serials'] = '\n'.join([s['serial_number'] for s in serials]) if serials else ''
            items.append(it_dict)

        sale['items'] = items
        sale['total_items'] = len(items)
        sale['total_quantity'] = total_qty
        
        return jsonify(sale)

    elif request.method == 'PUT':
        data = request.json or {}

        sale_type = data.get('sale_type')
        party_id = data.get('party_id')
        sale_date = (data.get('sale_date') or '').strip()
        invoice_number = (data.get('invoice_number') or '').strip()
        address = (data.get('address') or '').strip()
        description = (data.get('description') or '').strip()
        items = data.get('items') or []

        if not sale_type or sale_type not in ('Customer', 'Dealer'):
            return jsonify({'success': False, 'error': 'Invalid Sale Type.'}), 400
        if not party_id:
            return jsonify({'success': False, 'error': f'{sale_type} is required.'}), 400
        if not sale_date:
            return jsonify({'success': False, 'error': 'Sale date is required.'}), 400
        if not items:
            return jsonify({'success': False, 'error': 'At least one item is required.'}), 400

        parsed_items = []
        for idx, it in enumerate(items, 1):
            item_id = it.get('item_id')
            if not item_id:
                return jsonify({'success': False, 'error': f'Item is required for row #{idx}.'}), 400
            
            cursor.execute('SELECT * FROM items WHERE id = ?', (item_id,))
            item_row = cursor.fetchone()
            if not item_row:
                return jsonify({'success': False, 'error': f'Item in row #{idx} does not exist.'}), 400
                
            qty = int(it.get('quantity') or 0)
            if qty <= 0:
                return jsonify({'success': False, 'error': f'Quantity must be > 0 for {item_row["item_name"]}.'}), 400
                
            serial_required = bool(item_row['serial_required'])
            serials = it.get('serial_numbers') or []
            
            if serial_required:
                if len(serials) != qty:
                    return jsonify({'success': False, 'error': f"{qty} serial numbers required for {item_row['item_name']}, {len(serials)} entered."}), 400
                    
            parsed_items.append({
                'item_id': item_id,
                'quantity': qty,
                'serial_required': serial_required,
                'serials': serials
            })

        try:
            cursor.execute('''
                UPDATE sales 
                SET sale_type=?, party_id=?, address=?, invoice_number=?, sale_date=?, description=?
                WHERE id=?
            ''', (sale_type, party_id, address, invoice_number, sale_date, description, id))

            cursor.execute('DELETE FROM sale_items WHERE sale_id = ?', (id,))
            
            for p_item in parsed_items:
                cursor.execute('''
                    INSERT INTO sale_items (sale_id, item_id, quantity)
                    VALUES (?, ?, ?)
                ''', (id, p_item['item_id'], p_item['quantity']))
                sale_item_id = cursor.lastrowid
                
                if p_item['serial_required'] and p_item['serials']:
                    for sn in p_item['serials']:
                        cursor.execute('SELECT id FROM purchase_serial_numbers WHERE LOWER(serial_number) = LOWER(?)', (sn,))
                        p_row = cursor.fetchone()
                        ps_id = p_row['id'] if p_row else None
                        status = 'Found' if ps_id else 'Not Found'
                        cursor.execute('''
                            INSERT INTO sale_serial_numbers (sale_item_id, serial_number, purchase_serial_id, match_status)
                            VALUES (?, ?, ?, ?)
                        ''', (sale_item_id, sn, ps_id, status))

            db.commit()
            return jsonify({'success': True, 'message': 'Sale updated successfully.'})
        except Exception as e:
            db.rollback()
            return jsonify({'success': False, 'error': str(e)}), 400

    elif request.method == 'DELETE':
        try:
            cursor.execute('DELETE FROM sales WHERE id = ?', (id,))
            db.commit()
            return jsonify({'success': True, 'message': 'Sale deleted successfully.'})
        except Exception as e:
            db.rollback()
            return jsonify({'success': False, 'error': str(e)}), 400



# ----------------- PURCHASE REGISTER API -----------------

@app.route('/api/purchase_register', methods=['GET'])
def get_purchase_register():
    db = get_db()
    cursor = db.cursor()
    search = request.args.get('q', '').strip().lower()
    
    sql = '''
        SELECT p.*,
               pt.party_name as supplier_name,
               (SELECT COALESCE(SUM(pi.quantity), 0) FROM purchase_items pi JOIN items i ON pi.item_id = i.id WHERE pi.purchase_id = p.id AND i.item_type='Panel') as total_panels,
               (SELECT COALESCE(SUM(pi.quantity), 0) FROM purchase_items pi JOIN items i ON pi.item_id = i.id WHERE pi.purchase_id = p.id AND i.item_type='Inverter') as total_inverters,
               (SELECT COALESCE(SUM(pi.quantity), 0) FROM purchase_items pi WHERE pi.purchase_id = p.id) as total_quantity
        FROM purchases p
        JOIN parties pt ON p.supplier_id = pt.id
        WHERE 1=1
    '''
    params = []
    if search:
        sql += ''' AND (
            LOWER(p.purchase_number) LIKE ? OR 
            LOWER(pt.party_name) LIKE ? OR 
            LOWER(p.invoice_number) LIKE ? OR 
            LOWER(p.do_number) LIKE ? OR
            p.id IN (
                SELECT pi.purchase_id 
                FROM purchase_items pi 
                JOIN purchase_serial_numbers psn ON psn.purchase_item_id = pi.id 
                WHERE LOWER(psn.serial_number) LIKE ?
            )
        )'''
        wild = f"%{search}%"
        params.extend([wild, wild, wild, wild, wild])
        
    sql += " ORDER BY p.id DESC"
    cursor.execute(sql, params)
    
    results = []
    for r in cursor.fetchall():
        d = to_dict(r)
        d['formatted_date'] = format_indian_date(d['purchase_date'])
        results.append(d)
        
    return jsonify(results)

@app.route('/api/purchase_register/<int:id>', methods=['GET'])
def get_purchase_register_detail(id):
    db = get_db()
    cursor = db.cursor()
    
    # Header
    cursor.execute('''
        SELECT p.*, pt.party_name as supplier_name 
        FROM purchases p 
        JOIN parties pt ON p.supplier_id = pt.id 
        WHERE p.id = ?
    ''', (id,))
    p_row = cursor.fetchone()
    if not p_row:
        return jsonify({'error': 'Purchase not found'}), 404
        
    purchase = to_dict(p_row)
    purchase['formatted_date'] = format_indian_date(purchase['purchase_date'])
    
    # Items
    cursor.execute('''
        SELECT pi.id as purchase_item_id, pi.item_id, pi.quantity,
               i.item_name, i.item_type, i.serial_required
        FROM purchase_items pi
        JOIN items i ON pi.item_id = i.id
        WHERE pi.purchase_id = ?
    ''', (id,))
    items = [to_dict(r) for r in cursor.fetchall()]
    
    # Calculate Sold/Used
    for it in items:
        if it['serial_required']:
            # Count how many serials of this purchase item are found in sale_serial_numbers
            cursor.execute('''
                SELECT COUNT(*) FROM sale_serial_numbers ssn
                JOIN purchase_serial_numbers psn ON ssn.purchase_serial_id = psn.id
                WHERE psn.purchase_item_id = ?
            ''', (it['purchase_item_id'],))
            it['sold_qty'] = cursor.fetchone()[0]
            it['available_qty'] = it['quantity'] - it['sold_qty']
        else:
            # FIFO logic for non-serial tracked
            # Total sold globally
            cursor.execute('SELECT COALESCE(SUM(quantity), 0) FROM sale_items WHERE item_id = ?', (it['item_id'],))
            global_sold = cursor.fetchone()[0]
            
            # All purchases globally for this item
            cursor.execute('''
                SELECT pi.id as pi_id, pi.quantity 
                FROM purchase_items pi
                JOIN purchases p ON pi.purchase_id = p.id
                WHERE pi.item_id = ?
                ORDER BY p.purchase_date ASC, pi.id ASC
            ''', (it['item_id'],))
            all_purs = cursor.fetchall()
            
            sold_from_this = 0
            remaining_to_allocate = global_sold
            for p_it in all_purs:
                if remaining_to_allocate <= 0:
                    break
                qty_in_pur = p_it['quantity']
                alloc = min(qty_in_pur, remaining_to_allocate)
                remaining_to_allocate -= alloc
                if p_it['pi_id'] == it['purchase_item_id']:
                    sold_from_this = alloc
                    
            it['sold_qty'] = sold_from_this
            it['available_qty'] = it['quantity'] - sold_from_this

    purchase['summary'] = items
    
    # Serials
    cursor.execute('''
        SELECT 
            psn.serial_number,
            i.item_name,
            s.sale_number,
            s.sale_date,
            sp.party_name as sold_to
        FROM purchase_serial_numbers psn
        JOIN purchase_items pi ON psn.purchase_item_id = pi.id
        JOIN items i ON pi.item_id = i.id
        LEFT JOIN sale_serial_numbers ssn ON ssn.purchase_serial_id = psn.id
        LEFT JOIN sale_items si ON ssn.sale_item_id = si.id
        LEFT JOIN sales s ON si.sale_id = s.id
        LEFT JOIN parties sp ON s.party_id = sp.id
        WHERE pi.purchase_id = ?
        ORDER BY psn.id ASC
    ''', (id,))
    
    serials = []
    for r in cursor.fetchall():
        d = to_dict(r)
        if d['sale_number']:
            d['status'] = 'Sold'
            d['formatted_sale_date'] = format_indian_date(d['sale_date'])
        else:
            d['status'] = 'Available'
            d['formatted_sale_date'] = '-'
            d['sold_to'] = '-'
            d['sale_number'] = '-'
        serials.append(d)
        
    purchase['serials'] = serials

    return jsonify(purchase)


@app.route('/api/search/serial', methods=['GET'])
def search_serial():
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'error': 'Query required'}), 400
        
    db = get_db()
    cursor = db.cursor()
    
    # 1. Check purchase
    cursor.execute('''
        SELECT psn.serial_number, p.purchase_number, p.invoice_number AS purchase_invoice, p.do_number, p.purchase_date, party.party_name AS supplier_name, i.item_name, i.watt_capacity
        FROM purchase_serial_numbers psn
        JOIN purchase_items pi ON psn.purchase_item_id = pi.id
        JOIN purchases p ON pi.purchase_id = p.id
        JOIN parties party ON p.supplier_id = party.id
        JOIN items i ON pi.item_id = i.id
        WHERE LOWER(psn.serial_number) = LOWER(?)
    ''', (q,))
    p_row = cursor.fetchone()
    
    # 2. Check sale
    cursor.execute('''
        SELECT s.sale_number, s.invoice_number AS sale_invoice, s.sale_date, party.party_name, ssn.match_status, i.item_name, i.watt_capacity
        FROM sale_serial_numbers ssn
        JOIN sale_items si ON ssn.sale_item_id = si.id
        JOIN sales s ON si.sale_id = s.id
        JOIN parties party ON s.party_id = party.id
        JOIN items i ON si.item_id = i.id
        WHERE LOWER(ssn.serial_number) = LOWER(?)
    ''', (q,))
    s_row = cursor.fetchone()
    
    if not p_row and not s_row:
        return jsonify(None)
        
    res = {}
    if p_row:
        res['item_name'] = p_row['item_name']
        res['watt_capacity'] = p_row['watt_capacity']
        res['purchase'] = {
            'purchase_number': p_row['purchase_number'],
            'invoice_number': p_row['purchase_invoice'] or '-',
            'do_number': p_row['do_number'] or '-',
            'date': format_indian_date(p_row['purchase_date']),
            'supplier': p_row['supplier_name']
        }
    if s_row:
        if not p_row:
            res['item_name'] = s_row['item_name']
            res['watt_capacity'] = s_row['watt_capacity']
            res['purchase'] = None
        res['sale'] = {
            'sale_number': s_row['sale_number'],
            'invoice_number': s_row['sale_invoice'] or '-',
            'date': format_indian_date(s_row['sale_date']),
            'party': s_row['party_name'],
            'match_status': s_row['match_status']
        }
    else:
        res['sale'] = None
        
    return jsonify(res)


# ----------------- CLI / DESKTOP RUNNER -----------------


# ----------------- SYSTEM API -----------------

@app.route('/api/backup', methods=['GET'])
def backup_database():
    try:
        filename = f"solar_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        return send_file(DATABASE, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/backup_local', methods=['POST'])
def backup_local():
    import tkinter as tk
    from tkinter import filedialog
    import shutil
    import threading
    
    result = {'path': None, 'error': None}
    def ask():
        try:
            root = tk.Tk()
            root.attributes("-topmost", True)
            root.withdraw()
            file_path = filedialog.asksaveasfilename(
                parent=root,
                defaultextension=".db",
                initialfile=f"solar_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db",
                title="Save Backup As",
                filetypes=[("Database Files", "*.db")]
            )
            root.destroy()
            if file_path:
                shutil.copy2(DATABASE, file_path)
                result['path'] = file_path
        except Exception as e:
            result['error'] = str(e)

    t = threading.Thread(target=ask)
    t.start()
    t.join()
    
    if result['error']:
        return jsonify({'success': False, 'error': result['error']}), 500
    if result['path']:
        return jsonify({'success': True, 'message': f"Backup saved successfully to {result['path']}"})
    return jsonify({'success': False, 'error': 'Backup cancelled.'})

@app.route('/api/restore', methods=['POST'])
def restore_database():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.db'):
        return jsonify({'success': False, 'error': 'Invalid file format. Please select a .db file.'}), 400

    try:
        # Close current db connection in request
        db = getattr(g, '_database', None)
        if db is not None:
            db.close()
            g._database = None
            
        file.save(DATABASE)
        
        # Re-init db in case schema is missing/older
        init_db()
        return jsonify({'success': True, 'message': 'Database restored successfully! The application will now reload.'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/exit', methods=['POST'])
def exit_app():
    import os
    import threading
    def shutdown():
        os._exit(0)
    threading.Timer(0.5, shutdown).start()
    return jsonify({'success': True})

if __name__ == '__main__':
    migrate_legacy_db()
    # If there's at least one company, set the first as active by default
    _reg = load_registry()
    if _reg['companies']:
        # Find most recently opened
        _sorted = sorted(_reg['companies'], key=lambda c: c.get('last_opened') or '', reverse=True)
        set_active_database(_sorted[0]['id'])
    init_db()

    # Allow CLI control: --browser or --server
    use_browser = '--browser' in sys.argv or '--server' in sys.argv or os.environ.get('SOLAR_USE_BROWSER') == '1'

    port = 5000
    for idx, arg in enumerate(sys.argv):
        if arg == '--port' and idx + 1 < len(sys.argv):
            port = int(sys.argv[idx + 1])

    if use_browser:
        print(f"Starting Solar Inventory Server on http://127.0.0.1:{port}...")
        app.run(debug=True, host='0.0.0.0', port=port)
    else:
        try:
            import webview
            print("Launching Solar Inventory in Native Desktop Window...")
            webview.create_window(
                'Solar Inventory Management System',
                app,
                width=1320,
                height=840,
                min_size=(1024, 700),
                maximized=True
            )
            webview.start(icon=os.path.join(os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__)), "icon.ico"), )
        except Exception as e:
            print(f"pywebview GUI could not be initialized ({e}). Falling back to browser server...")
            import webbrowser
            webbrowser.open(f'http://127.0.0.1:{port}')
            app.run(debug=False, host='127.0.0.1', port=port)
