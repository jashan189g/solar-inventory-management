import re

def patch_backend():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    new_func = """@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    db = get_db()
    cursor = db.cursor()

    # 1. Base counts
    cursor.execute('SELECT COUNT(*) FROM purchases')
    total_purchases = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM sales')
    total_sales = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM sales WHERE sale_type="Customer"')
    total_customer_sales = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM sales WHERE sale_type="Dealer"')
    total_dealer_sales = cursor.fetchone()[0]

    # 2. Get all active items with their metrics
    cursor.execute('''
        SELECT 
            i.id,
            i.item_name,
            i.item_type,
            i.watt_capacity,
            i.dcr,
            i.serial_required,
            COALESCE((SELECT SUM(quantity) FROM purchase_items WHERE item_id = i.id), 0) AS purchased_qty,
            COALESCE((SELECT SUM(quantity) FROM sale_items WHERE item_id = i.id), 0) AS sold_qty
        FROM items i
        WHERE i.status = 'Active'
    ''')
    items = [to_dict(r) for r in cursor.fetchall()]

    cursor.execute('''
        SELECT item_id, COUNT(*) as available_serials
        FROM purchase_serial_numbers 
        WHERE id NOT IN (
            SELECT purchase_serial_id 
            FROM sale_serial_numbers 
            WHERE purchase_serial_id IS NOT NULL
        )
        GROUP BY item_id
    ''')
    available_serials_map = {r['item_id']: r['available_serials'] for r in cursor.fetchall()}

    panel_stock = []
    inverter_stock = []
    kit_stock_map = {}

    tot_panels_avail = 0
    tot_inverters_avail = 0
    tot_kits_avail = 0
    
    tot_purchased_panels = 0
    tot_purchased_inverters = 0
    tot_sold_panels = 0
    tot_sold_inverters = 0
    tot_sold_kits = 0

    for it in items:
        avail = 0
        if it['serial_required']:
            avail = available_serials_map.get(it['id'], 0)
        else:
            avail = it['purchased_qty'] - it['sold_qty']

        if it['item_type'] == 'Panel':
            tot_panels_avail += avail
            tot_purchased_panels += it['purchased_qty']
            tot_sold_panels += it['sold_qty']
            panel_stock.append({
                'item_name': it['item_name'],
                'watt': it['watt_capacity'],
                'dcr': it['dcr'],
                'available': avail
            })
        elif it['item_type'] == 'Inverter':
            tot_inverters_avail += avail
            tot_purchased_inverters += it['purchased_qty']
            tot_sold_inverters += it['sold_qty']
            inverter_stock.append({
                'capacity': it['watt_capacity'],
                'available': avail
            })
            
            cap = it['watt_capacity']
            if cap not in kit_stock_map:
                kit_stock_map[cap] = {'capacity': cap, 'purchased': 0, 'sold': 0, 'available': 0}
            kit_stock_map[cap]['purchased'] += it['purchased_qty']
            kit_stock_map[cap]['available'] += avail
            tot_kits_avail += avail
            
        elif it['item_type'] == 'Kit':
            tot_sold_kits += it['sold_qty']
            cap = it['watt_capacity']
            if cap not in kit_stock_map:
                kit_stock_map[cap] = {'capacity': cap, 'purchased': 0, 'sold': 0, 'available': 0}
            kit_stock_map[cap]['sold'] += it['sold_qty']

    kit_stock = list(kit_stock_map.values())

    # 3. Recent Activity
    cursor.execute('''
        SELECT 'Purchase' as type, purchase_number as ref_no, purchase_date as action_date, p.party_name, description, pur.created_at
        FROM purchases pur
        JOIN parties p ON pur.supplier_id = p.id
        ORDER BY pur.id DESC LIMIT 6
    ''')
    recent_purchases = [to_dict(r) for r in cursor.fetchall()]

    cursor.execute('''
        SELECT 'Sale (' || sale_type || ')' as type, sale_number as ref_no, sale_date as action_date, p.party_name, description, s.created_at
        FROM sales s
        JOIN parties p ON s.party_id = p.id
        ORDER BY s.id DESC LIMIT 6
    ''')
    recent_sales = [to_dict(r) for r in cursor.fetchall()]

    all_activity = recent_purchases + recent_sales
    all_activity.sort(key=lambda x: x['created_at'], reverse=True)
    recent_activity = all_activity[:6]

    return jsonify({
        'summary': {
            'total_panels_available': tot_panels_avail,
            'total_inverters_available': tot_inverters_avail,
            'total_kits_available': tot_kits_avail,
            'total_purchases': total_purchases,
            'total_sales': total_sales
        },
        'panel_stock': panel_stock,
        'inverter_stock': inverter_stock,
        'kit_stock': kit_stock,
        'purchase_sales_summary': {
            'purchased_entries': total_purchases,
            'purchased_panels': tot_purchased_panels,
            'purchased_inverters': tot_purchased_inverters,
            'customer_sales': total_customer_sales,
            'dealer_sales': total_dealer_sales,
            'sold_panels': tot_sold_panels,
            'sold_inverters': tot_sold_inverters,
            'sold_kits': tot_sold_kits
        },
        'recent_activity': recent_activity
    })"""

    # regex to find the old get_dashboard_stats and replace it
    pattern = re.compile(r"@app\.route\('/api/dashboard/stats'.*?(?=@app\.route)", re.DOTALL)
    
    # Actually wait, it's easier to just do string split
    start_marker = "@app.route('/api/dashboard/stats', methods=['GET'])"
    end_marker = "@app.route('/api/items', methods=['GET', 'POST'])"
    
    start_idx = content.find(start_marker)
    end_idx = content.find(end_marker)
    
    if start_idx != -1 and end_idx != -1:
        new_content = content[:start_idx] + new_func + '\n\n\n' + content[end_idx:]
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("Backend patched.")
    else:
        print("Could not find markers.")

if __name__ == '__main__':
    patch_backend()
