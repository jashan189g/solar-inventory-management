import re

def patch_backend():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    new_endpoints = """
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

"""

    # Insert before API search serial
    start_marker = "@app.route('/api/search/serial', methods=['GET'])"
    idx = content.find(start_marker)
    if idx != -1:
        new_content = content[:idx] + new_endpoints + '\n' + content[idx:]
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("Register API patched successfully.")
    else:
        print("Marker not found.")

if __name__ == '__main__':
    patch_backend()
