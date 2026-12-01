import os, re

APP_FILE = 'app.py'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    new_api = """@app.route('/api/reports', methods=['GET'])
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
        JOIN sale_items si ON s.id = s.sale_id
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
    return jsonify(serials)"""

    new_content = re.sub(r'@app\.route\(\'/api/reports\'.*?return jsonify\(report\)', new_api, content, flags=re.DOTALL)
    
    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Backend patched successfully")

if __name__ == '__main__':
    patch()
