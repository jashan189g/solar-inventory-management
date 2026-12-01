"""Patch backend for Opening Stock purchase logic."""
import re

app_py = open('app.py', 'r', encoding='utf-8').read()

old_validation = '''        # 1. Validation: Supplier is required
        if not supplier_id:
            return jsonify({'success': False, 'error': 'Supplier is required.'}), 400

        cursor.execute('SELECT id, party_name FROM parties WHERE id = ?', (supplier_id,))
        supplier_row = cursor.fetchone()
        if not supplier_row:
            return jsonify({'success': False, 'error': 'Selected Supplier does not exist.'}), 400'''

new_validation = '''        is_opening_stock = data.get('is_opening_stock', False)

        # 1. Validation: Supplier is required (or handle opening stock)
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

            cursor.execute('SELECT id, party_name FROM parties WHERE id = ?', (supplier_id,))
            supplier_row = cursor.fetchone()
            if not supplier_row:
                return jsonify({'success': False, 'error': 'Selected Supplier does not exist.'}), 400'''

if old_validation in app_py:
    app_py = app_py.replace(old_validation, new_validation)
    open('app.py', 'w', encoding='utf-8').write(app_py)
    print("Backend patched successfully.")
else:
    print("Failed to find block in app.py")
