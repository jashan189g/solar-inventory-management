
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
    # Find all 'Not Found' sale serials that now have a matching purchase serial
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
