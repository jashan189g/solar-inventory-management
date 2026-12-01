import os

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    content = content.replace('v-for="k in reports.kit_sales"', 'v-for="(k, idx) in reports.kit_sales" :key="idx"')
    content = content.replace('v-for="i in reports.sales_breakdown"', 'v-for="(i, idx) in reports.sales_breakdown" :key="idx"')
    content = content.replace('v-for="i in reports.purchases_breakdown"', 'v-for="(i, idx) in reports.purchases_breakdown" :key="idx"')
    content = content.replace('v-for="p in reports.panel_report"', 'v-for="(p, idx) in reports.panel_report" :key="idx"')
    content = content.replace('v-for="i in reports.inverter_report"', 'v-for="(i, idx) in reports.inverter_report" :key="idx"')
    content = content.replace('v-for="sp in reports.sales_by_party"', 'v-for="(sp, idx) in reports.sales_by_party" :key="idx"')
    content = content.replace('v-for="t in reports.trend_data"', 'v-for="(t, idx) in reports.trend_data" :key="idx"')

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed keys")

if __name__ == '__main__':
    patch()
