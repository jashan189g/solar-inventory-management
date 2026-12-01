import re

def patch_backend():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    new_endpoints = """@app.route('/api/sales/<int:id>', methods=['GET', 'PUT', 'DELETE'])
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
            it_dict['raw_serials'] = '\\n'.join([s['serial_number'] for s in serials]) if serials else ''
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
            return jsonify({'success': False, 'error': str(e)}), 400"""

    start_marker = "@app.route('/api/sales/<int:id>', methods=['GET'])"
    end_marker = "@app.route('/api/search/serial', methods=['GET'])"
    
    start_idx = content.find(start_marker)
    end_idx = content.find(end_marker)
    
    if start_idx != -1 and end_idx != -1:
        new_content = content[:start_idx] + new_endpoints + '\n\n\n' + content[end_idx:]
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("Sales API patched successfully.")
    else:
        print("Could not find markers.")

if __name__ == '__main__':
    patch_backend()
