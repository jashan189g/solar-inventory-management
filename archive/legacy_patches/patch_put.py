"""Patch PUT purchase logic for opening stock and correct serials parsing."""

app_py = open('app.py', 'r', encoding='utf-8').read()

old_put_supplier = '''        # Validation
        if not supplier_id:
            return jsonify({'success': False, 'error': 'Supplier is required.'}), 400

        cursor.execute('SELECT id FROM parties WHERE id = ?', (supplier_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'error': 'Selected Supplier does not exist.'}), 400'''

new_put_supplier = '''        is_opening_stock = data.get('is_opening_stock', False)
        # Validation
        if is_opening_stock and not supplier_id:
            # Create or find a generic "Opening Stock" supplier
            cursor.execute("SELECT id FROM parties WHERE party_name = 'Opening Stock' AND party_type = 'Supplier'")
            os_supplier = cursor.fetchone()
            if os_supplier:
                supplier_id = os_supplier['id']
            else:
                cursor.execute("INSERT INTO parties (party_name, party_type, phone, email, address) VALUES (?, ?, ?, ?, ?)",
                               ('Opening Stock', 'Supplier', '', '', 'System Generated'))
                supplier_id = cursor.lastrowid
        else:
            if not supplier_id:
                return jsonify({'success': False, 'error': 'Supplier is required.'}), 400

            cursor.execute('SELECT id FROM parties WHERE id = ?', (supplier_id,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'error': 'Selected Supplier does not exist.'}), 400'''

if old_put_supplier in app_py:
    app_py = app_py.replace(old_put_supplier, new_put_supplier)
    print("PUT supplier validation updated")
else:
    print("Failed to find PUT supplier validation")

old_put_serials = '''            raw_serials = it.get('serial_numbers') or []
            if isinstance(raw_serials, str):
                serials = [line.strip() for line in raw_serials.split('\\n') if line.strip()]
            elif isinstance(raw_serials, list):
                serials = [str(s).strip() for s in raw_serials if str(s).strip()]
            else:
                serials = []

            serial_required = bool(item_row['serial_required'])

            if serial_required:
                if len(serials) != quantity:
                    return jsonify({
                        'success': False,
                        'error': f"{quantity} serial numbers are required. Only {len(serials)} entered."
                    }), 400'''

new_put_serials = '''            raw_serials_input = it.get('serial_numbers') or []
            if isinstance(raw_serials_input, str):
                serials = [s.strip() for s in raw_serials_input.split('\\n') if s.strip()]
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
                    }), 400'''

if old_put_serials in app_py:
    app_py = app_py.replace(old_put_serials, new_put_serials)
    print("PUT serials parsing updated")
else:
    print("Failed to find PUT serials parsing")

open('app.py', 'w', encoding='utf-8').write(app_py)
print("app.py updated.")
