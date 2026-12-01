"""
Patch app.py to support multi-company management.
Architecture:
  - companies_registry.json: stores list of companies with metadata
  - Each company has its own .db file in a 'companies/' subdirectory
  - The global DATABASE variable is dynamically switched when opening a company
  - The existing solar.db (if present) is migrated as the first company
"""
import os, json, re

APP_FILE = 'app.py'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # ============================================================
    # 1. Replace the DATABASE global and get_db setup (lines 1-27)
    # ============================================================
    old_header = """import os
import sys
import json
import sqlite3
import re
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file, g

if getattr(sys, 'frozen', False):
    template_folder = os.path.join(sys._MEIPASS, 'templates')
    application_path = os.path.dirname(sys.executable)
else:
    template_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates')
    application_path = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder=template_folder)
DATABASE = os.path.join(application_path, 'solar.db')


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
    return db"""

    new_header = """import os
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
    \"\"\"If solar.db exists and no registry, migrate it as the first company.\"\"\"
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
    return db"""

    content = content.replace(old_header, new_header)

    # ============================================================
    # 2. Add Company Management API endpoints before the main routes
    # ============================================================
    company_api = '''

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
    
    return jsonify({'success': True, 'message': f"Company \\'{target['name']}\\' deleted successfully."})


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
        return jsonify({'success': True, 'message': f"Company \\'{target['name']}\\' data replaced successfully."})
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
        return jsonify({'success': True, 'message': f"Company \\'{company['name']}\\' restored successfully.", 'company': company})

'''

    # Insert before "# ----------------- MAIN PAGES -----------------"
    content = content.replace("# ----------------- MAIN PAGES -----------------", company_api + "\n# ----------------- MAIN PAGES -----------------")

    # ============================================================
    # 3. Update init_db main call to migrate legacy + handle multi-company
    # ============================================================
    old_main = """if __name__ == '__main__':
    init_db()"""
    new_main = """if __name__ == '__main__':
    migrate_legacy_db()
    # If there's at least one company, set the first as active by default
    _reg = load_registry()
    if _reg['companies']:
        # Find most recently opened
        _sorted = sorted(_reg['companies'], key=lambda c: c.get('last_opened') or '', reverse=True)
        set_active_database(_sorted[0]['id'])
    init_db()"""
    content = content.replace(old_main, new_main)

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Backend multi-company patch applied successfully.")


if __name__ == '__main__':
    patch()
