"""
Phase 1: Database schema migration + backend API updates
for serial-level watt/model tracking.
"""

APP_FILE = 'app.py'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # ── 1. Add columns to purchase_serial_numbers table ──
    # Add watt, inverter_model, capacity columns
    migration_code = """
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

"""
    if "serial-level attributes" not in content:
        content = content.replace("    db.commit()\n    db.close()", migration_code + "    db.commit()\n    db.close()")
        print("[1] Migration code added")

    # ── 2. Update purchase creation to store watt/model per serial ──
    old_serial_insert = """                if p_item['serial_required'] and p_item['serials']:
                    serial_tuples = [
                        (purchase_item_id, p_item['item_id'], sn)
                        for sn in p_item['serials']
                    ]
                    cursor.executemany(\'\'\'
                        INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number)
                        VALUES (?, ?, ?)
                    \'\'\', serial_tuples)"""

    new_serial_insert = """                if p_item['serial_required'] and p_item['serials']:
                    for sn_data in p_item['serials']:
                        if isinstance(sn_data, dict):
                            cursor.execute(\'\'\'
                                INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number, watt, inverter_model, capacity)
                                VALUES (?, ?, ?, ?, ?, ?)
                            \'\'\', (purchase_item_id, p_item['item_id'], sn_data['serial'],
                                   sn_data.get('watt', ''), sn_data.get('inverter_model', ''), sn_data.get('capacity', '')))
                        else:
                            cursor.execute(\'\'\'
                                INSERT INTO purchase_serial_numbers (purchase_item_id, item_id, serial_number)
                                VALUES (?, ?, ?)
                            \'\'\', (purchase_item_id, p_item['item_id'], sn_data))"""

    if "sn_data['serial']" not in content:
        content = content.replace(old_serial_insert, new_serial_insert)
        print("[2] Purchase serial insert updated")

    # ── 3. Update parsed_items to pass serial objects ──
    old_parsed = """            parsed_items.append({
                'item_id': item_id,
                'quantity': quantity,
                'serial_required': serial_required,
                'serials': serials if serial_required else []
            })"""

    new_parsed = """            # Accept serial objects with watt/model or plain strings
            serial_data = []
            if serial_required:
                raw_serials = item.get('serial_numbers', [])
                if raw_serials and isinstance(raw_serials[0], dict):
                    serial_data = raw_serials
                else:
                    serial_data = serials  # plain string list for backward compat

            parsed_items.append({
                'item_id': item_id,
                'quantity': quantity,
                'serial_required': serial_required,
                'serials': serial_data
            })"""

    if "serial_data = []" not in content:
        content = content.replace(old_parsed, new_parsed)
        print("[3] Parsed items updated")

    # ── 4. Add serial lookup API for sales ──
    serial_lookup_api = """
@app.route('/api/serial-lookup/<serial>', methods=['GET'])
def serial_lookup(serial):
    db = get_db()
    c = db.cursor()
    c.execute(\'\'\'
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
    \'\'\', (serial,))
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

"""

    if '/api/serial-lookup/' not in content:
        content = content.replace("# ----------------- RETURNS & REPLACEMENTS API -----------------",
                                  serial_lookup_api + "# ----------------- RETURNS & REPLACEMENTS API -----------------")
        print("[4] Serial lookup API added")

    # ── 5. Update dashboard stats to use serial-level watt for panel stock ──
    old_panel_stock = """            panel_stock.append({
                'item_name': it['item_name'],
                'watt': it['watt_capacity'],
                'dcr': it['dcr'],
                'available': avail
            })"""

    new_panel_stock = """            panel_stock.append({
                'item_name': it['item_name'],
                'watt': it.get('watt_capacity', ''),
                'dcr': it['dcr'],
                'available': avail
            })"""

    content = content.replace(old_panel_stock, new_panel_stock)

    # ── 6. Add serial-level stock breakdown API ──
    stock_api = """
@app.route('/api/stock/serial-breakdown', methods=['GET'])
def serial_stock_breakdown():
    db = get_db()
    c = db.cursor()
    
    # Panel stock by watt (from serial level)
    c.execute(\'\'\'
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
    \'\'\')
    panels = [dict(r) for r in c.fetchall()]
    
    # Inverter stock by capacity (from serial level)
    c.execute(\'\'\'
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
    \'\'\')
    inverters = [dict(r) for r in c.fetchall()]
    
    return jsonify({'panels': panels, 'inverters': inverters})

"""

    if '/api/stock/serial-breakdown' not in content:
        content = content.replace("# ----------------- RETURNS & REPLACEMENTS API -----------------",
                                  stock_api + "# ----------------- RETURNS & REPLACEMENTS API -----------------")
        print("[5] Stock breakdown API added")

    # ── 7. Update purchase detail GET to include watt/model ──
    old_serial_select = """                SELECT serial_number FROM purchase_serial_numbers"""
    new_serial_select = """                SELECT serial_number, watt, inverter_model, capacity FROM purchase_serial_numbers"""

    if "watt, inverter_model, capacity FROM purchase_serial_numbers" not in content:
        # Only replace in the purchase detail context (first two occurrences)
        content = content.replace(old_serial_select, new_serial_select, 2)
        print("[6] Purchase detail serial select updated")

    # ── 8. Make watt_capacity optional in items table (for new items) ──
    old_items_schema = "            watt_capacity TEXT NOT NULL,"
    new_items_schema = "            watt_capacity TEXT DEFAULT '',"
    if old_items_schema in content:
        content = content.replace(old_items_schema, new_items_schema)
        print("[7] Items schema watt_capacity made optional")

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Backend patch complete.")

if __name__ == '__main__':
    patch()
