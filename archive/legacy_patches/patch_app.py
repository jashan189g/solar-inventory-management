import sys

def patch():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Inject auto match into POST purchase
    if 'auto_match_sale_serials(db)' not in content:
        content = content.replace(
            'db.commit()\n            return jsonify({',
            'db.commit()\n            auto_match_sale_serials(db)\n            return jsonify({'
        )
    
    # Check if sales API is already there
    if '# ----------------- SALES API -----------------' in content:
        print("Sales API already injected.")
        return

    sales_api = """
def get_next_sale_number(db):
    cursor = db.cursor()
    cursor.execute('SELECT sale_number FROM sales ORDER BY id DESC LIMIT 1')
    row = cursor.fetchone()
    if row and row['sale_number']:
        last_num = row['sale_number']
        import re
        match = re.search(r'(\\d+)', last_num)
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

@app.route('/api/sales/<int:id>', methods=['GET'])
def sale_detail(id):
    db = get_db()
    cursor = db.cursor()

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
            SELECT ssn.serial_number, ssn.match_status, p.do_number
            FROM sale_serial_numbers ssn
            LEFT JOIN purchase_serial_numbers psn ON ssn.purchase_serial_id = psn.id
            LEFT JOIN purchase_items pi ON psn.purchase_item_id = pi.id
            LEFT JOIN purchases p ON pi.purchase_id = p.id
            WHERE ssn.sale_item_id = ?
            ORDER BY ssn.id ASC
        ''', (it_dict['sale_item_id'],))
        it_dict['serials'] = [to_dict(s) for s in cursor.fetchall()]
        items.append(it_dict)

    sale['items'] = items
    sale['total_items'] = len(items)
    sale['total_quantity'] = total_qty
    return jsonify(sale)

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

"""

    content = content.replace('# ----------------- CLI / DESKTOP RUNNER -----------------', sales_api + '\n# ----------------- CLI / DESKTOP RUNNER -----------------')

    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
        
if __name__ == '__main__':
    patch()
