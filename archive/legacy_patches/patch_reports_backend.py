"""
Backend patch for Reports functionality.
"""
import os

APP_FILE = 'app.py'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    reports_api = """
# ----------------- REPORTS API -----------------

@app.route('/api/reports', methods=['GET'])
def generate_reports():
    db = get_db()
    cursor = db.cursor()
    
    start_date = request.args.get('from', '2000-01-01')
    end_date = request.args.get('to', '2099-12-31')
    
    report = {
        'sales_summary': {},
        'sales_breakdown': [],
        'kit_sales': [],
        'purchases_summary': {},
        'purchases_breakdown': [],
        'monthly_summary': [],
        'panel_report': [],
        'inverter_report': [],
        'sales_by_party': [],
        'purchases_by_supplier': [],
        'trend_data': []
    }

    # --- Sales Summary ---
    cursor.execute('''
        SELECT 
            COUNT(DISTINCT s.id) as total_sales,
            SUM(CASE WHEN s.sale_type = 'Customer' THEN 1 ELSE 0 END) as customer_sales,
            SUM(CASE WHEN s.sale_type = 'Dealer' THEN 1 ELSE 0 END) as dealer_sales,
            COALESCE(SUM(CASE WHEN i.item_type = 'Panel' THEN si.quantity ELSE 0 END), 0) as total_panels_sold,
            COALESCE(SUM(CASE WHEN i.item_type = 'Inverter' THEN si.quantity ELSE 0 END), 0) as total_inverters_sold
        FROM sales s
        LEFT JOIN sale_items si ON s.id = si.sale_id
        LEFT JOIN items i ON si.item_id = i.id
        WHERE s.sale_date BETWEEN ? AND ?
    ''', (start_date, end_date))
    row = cursor.fetchone()
    report['sales_summary'] = {
        'total_sales': row['total_sales'] or 0,
        'customer_sales': row['customer_sales'] or 0,
        'dealer_sales': row['dealer_sales'] or 0,
        'total_panels_sold': row['total_panels_sold'],
        'total_inverters_sold': row['total_inverters_sold'],
        'total_kits_sold': row['total_inverters_sold']  # Kit sales = Inverter sales
    }

    # --- Purchases Summary ---
    cursor.execute('''
        SELECT 
            COUNT(DISTINCT p.id) as total_purchases,
            COALESCE(SUM(CASE WHEN i.item_type = 'Panel' THEN pi.quantity ELSE 0 END), 0) as total_panels_purchased,
            COALESCE(SUM(CASE WHEN i.item_type = 'Inverter' THEN pi.quantity ELSE 0 END), 0) as total_inverters_purchased,
            COALESCE(SUM(pi.quantity), 0) as total_quantity
        FROM purchases p
        LEFT JOIN purchase_items pi ON p.id = pi.purchase_id
        LEFT JOIN items i ON pi.item_id = i.id
        WHERE p.purchase_date BETWEEN ? AND ?
    ''', (start_date, end_date))
    row = cursor.fetchone()
    report['purchases_summary'] = {
        'total_purchases': row['total_purchases'] or 0,
        'total_panels_purchased': row['total_panels_purchased'],
        'total_inverters_purchased': row['total_inverters_purchased'],
        'total_quantity': row['total_quantity']
    }

    # --- Sales Breakdown ---
    cursor.execute('''
        SELECT 
            i.item_name, i.watt_capacity, i.dcr, i.item_type,
            SUM(si.quantity) as qty_sold
        FROM sales s
        JOIN sale_items si ON s.id = si.sale_id
        JOIN items i ON si.item_id = i.id
        WHERE s.sale_date BETWEEN ? AND ?
        GROUP BY i.id
        ORDER BY i.item_type DESC, i.watt_capacity ASC
    ''', (start_date, end_date))
    report['sales_breakdown'] = [dict(r) for r in cursor.fetchall()]

    # --- Purchases Breakdown ---
    cursor.execute('''
        SELECT 
            i.item_name, i.watt_capacity, i.dcr, i.item_type,
            SUM(pi.quantity) as qty_purchased
        FROM purchases p
        JOIN purchase_items pi ON p.id = pi.purchase_id
        JOIN items i ON pi.item_id = i.id
        WHERE p.purchase_date BETWEEN ? AND ?
        GROUP BY i.id
        ORDER BY i.item_type DESC, i.watt_capacity ASC
    ''', (start_date, end_date))
    report['purchases_breakdown'] = [dict(r) for r in cursor.fetchall()]

    # --- Kit Sales Report ---
    cursor.execute('''
        SELECT i.watt_capacity, SUM(si.quantity) as kits_sold
        FROM sales s
        JOIN sale_items si ON s.id = si.sale_id
        JOIN items i ON si.item_id = i.id
        WHERE s.sale_date BETWEEN ? AND ? AND i.item_type = 'Inverter'
        GROUP BY i.watt_capacity
    ''', (start_date, end_date))
    report['kit_sales'] = [dict(r) for r in cursor.fetchall()]

    # --- Panel Report ---
    cursor.execute('''
        SELECT 
            i.dcr, i.watt_capacity,
            COALESCE(SUM(pi.quantity), 0) as purchased,
            (SELECT COALESCE(SUM(si.quantity), 0) 
             FROM sale_items si JOIN sales s ON si.sale_id = s.id 
             WHERE si.item_id = i.id AND s.sale_date BETWEEN ? AND ?) as sold
        FROM items i
        LEFT JOIN purchase_items pi ON i.id = pi.item_id 
        LEFT JOIN purchases p ON pi.purchase_id = p.id AND p.purchase_date BETWEEN ? AND ?
        WHERE i.item_type = 'Panel'
        GROUP BY i.dcr, i.watt_capacity
    ''', (start_date, end_date, start_date, end_date))
    report['panel_report'] = [dict(r) for r in cursor.fetchall()]

    # --- Inverter Report (includes Available Now logic) ---
    # Global purchases
    cursor.execute('''
        SELECT item_id, COALESCE(SUM(quantity), 0) as global_pur
        FROM purchase_items
        GROUP BY item_id
    ''')
    global_pur = {r['item_id']: r['global_pur'] for r in cursor.fetchall()}
    
    # Global sales
    cursor.execute('''
        SELECT item_id, COALESCE(SUM(quantity), 0) as global_sold
        FROM sale_items
        GROUP BY item_id
    ''')
    global_sold = {r['item_id']: r['global_sold'] for r in cursor.fetchall()}

    cursor.execute('''
        SELECT 
            i.id, i.watt_capacity,
            COALESCE(SUM(pi.quantity), 0) as purchased,
            (SELECT COALESCE(SUM(si.quantity), 0) 
             FROM sale_items si JOIN sales s ON si.sale_id = s.id 
             WHERE si.item_id = i.id AND s.sale_date BETWEEN ? AND ?) as sold
        FROM items i
        LEFT JOIN purchase_items pi ON i.id = pi.item_id 
        LEFT JOIN purchases p ON pi.purchase_id = p.id AND p.purchase_date BETWEEN ? AND ?
        WHERE i.item_type = 'Inverter'
        GROUP BY i.id
    ''', (start_date, end_date, start_date, end_date))
    
    inverters = []
    for r in cursor.fetchall():
        row_dict = dict(r)
        avail = global_pur.get(r['id'], 0) - global_sold.get(r['id'], 0)
        row_dict['available_now'] = avail
        inverters.append(row_dict)
    report['inverter_report'] = inverters

    # --- Sales by Party ---
    cursor.execute('''
        SELECT 
            pa.party_name, s.sale_type,
            COALESCE(SUM(CASE WHEN i.item_type = 'Panel' THEN si.quantity ELSE 0 END), 0) as panels,
            COALESCE(SUM(CASE WHEN i.item_type = 'Inverter' THEN si.quantity ELSE 0 END), 0) as inverters
        FROM sales s
        JOIN parties pa ON s.party_id = pa.id
        JOIN sale_items si ON s.id = si.sale_id
        JOIN items i ON si.item_id = i.id
        WHERE s.sale_date BETWEEN ? AND ?
        GROUP BY pa.id, s.sale_type
    ''', (start_date, end_date))
    
    sales_party = []
    for r in cursor.fetchall():
        rd = dict(r)
        rd['kits'] = rd['inverters']
        rd['total'] = rd['panels'] + rd['inverters']
        sales_party.append(rd)
    report['sales_by_party'] = sales_party

    # --- Purchases by Supplier ---
    cursor.execute('''
        SELECT 
            pa.party_name, COUNT(DISTINCT p.id) as entries,
            COALESCE(SUM(CASE WHEN i.item_type = 'Panel' THEN pi.quantity ELSE 0 END), 0) as panels,
            COALESCE(SUM(CASE WHEN i.item_type = 'Inverter' THEN pi.quantity ELSE 0 END), 0) as inverters,
            COALESCE(SUM(pi.quantity), 0) as total_qty
        FROM purchases p
        JOIN parties pa ON p.supplier_id = pa.id
        JOIN purchase_items pi ON p.id = pi.purchase_id
        JOIN items i ON pi.item_id = i.id
        WHERE p.purchase_date BETWEEN ? AND ?
        GROUP BY pa.id
    ''', (start_date, end_date))
    report['purchases_by_supplier'] = [dict(r) for r in cursor.fetchall()]

    # --- Trend Data (Monthly grouping for both Sales and Purchases) ---
    # We will build a unified monthly view
    trend_map = {}
    
    # Sales Trend
    cursor.execute('''
        SELECT 
            strftime('%Y-%m', s.sale_date) as month,
            COALESCE(SUM(CASE WHEN i.item_type = 'Panel' THEN si.quantity ELSE 0 END), 0) as panels_sold,
            COALESCE(SUM(CASE WHEN i.item_type = 'Inverter' THEN si.quantity ELSE 0 END), 0) as inverters_sold
        FROM sales s
        JOIN sale_items si ON s.id = si.sale_id
        JOIN items i ON si.item_id = i.id
        WHERE s.sale_date BETWEEN ? AND ?
        GROUP BY month
    ''', (start_date, end_date))
    for r in cursor.fetchall():
        m = r['month']
        if m not in trend_map: trend_map[m] = {'month': m, 'panels_sold': 0, 'inverters_sold': 0, 'kits_sold': 0, 'panels_purchased': 0, 'inverters_purchased': 0}
        trend_map[m]['panels_sold'] += r['panels_sold']
        trend_map[m]['inverters_sold'] += r['inverters_sold']
        trend_map[m]['kits_sold'] += r['inverters_sold']

    # Purchases Trend
    cursor.execute('''
        SELECT 
            strftime('%Y-%m', p.purchase_date) as month,
            COALESCE(SUM(CASE WHEN i.item_type = 'Panel' THEN pi.quantity ELSE 0 END), 0) as panels_purchased,
            COALESCE(SUM(CASE WHEN i.item_type = 'Inverter' THEN pi.quantity ELSE 0 END), 0) as inverters_purchased
        FROM purchases p
        JOIN purchase_items pi ON p.id = pi.purchase_id
        JOIN items i ON pi.item_id = i.id
        WHERE p.purchase_date BETWEEN ? AND ?
        GROUP BY month
    ''', (start_date, end_date))
    for r in cursor.fetchall():
        m = r['month']
        if m not in trend_map: trend_map[m] = {'month': m, 'panels_sold': 0, 'inverters_sold': 0, 'kits_sold': 0, 'panels_purchased': 0, 'inverters_purchased': 0}
        trend_map[m]['panels_purchased'] += r['panels_purchased']
        trend_map[m]['inverters_purchased'] += r['inverters_purchased']
        
    report['trend_data'] = sorted(list(trend_map.values()), key=lambda x: x['month'])

    return jsonify(report)

"""

    if '/api/reports' not in content:
        content = content.replace("# ----------------- MAIN PAGES -----------------", reports_api + "\n# ----------------- MAIN PAGES -----------------")
        with open(APP_FILE, 'w', encoding='utf-8') as f:
            f.write(content)
        print("Backend reports API applied successfully.")
    else:
        print("Reports API already exists.")

if __name__ == '__main__':
    patch()
