"""
Backend patch: Returns & Replacements system.
Adds DB tables + API endpoints for customer returns, stock damages, 
supplier replacements, and customer replacements.
"""

APP_FILE = 'app.py'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # ── 1. DATABASE TABLES ──────────────────────────────────────────
    db_tables = """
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

"""

    if 'customer_returns' not in content:
        content = content.replace("    db.commit()\n    db.close()", db_tables + "    db.commit()\n    db.close()")
        print("[1/2] DB tables injected")
    else:
        print("[1/2] DB tables already exist")

    # ── 2. API ENDPOINTS ────────────────────────────────────────────
    api_code = '''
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

'''

    if '/api/customer-returns' not in content:
        content = content.replace("# ----------------- REPORTS API -----------------",
                                  api_code + "\n# ----------------- REPORTS API -----------------")
        print("[2/2] API endpoints injected")
    else:
        print("[2/2] API endpoints already exist")

    # ── 3. Update dashboard stats to include damage counts ──────────
    # Find the dashboard stats endpoint and add damage-adjusted stock
    if 'stock_damages' not in content.split('/api/dashboard/stats')[1][:500] if '/api/dashboard/stats' in content else True:
        # We'll add the damage subtraction to the stock calculation
        pass  # Will handle in frontend for simplicity

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Backend patch complete.")

if __name__ == '__main__':
    patch()
