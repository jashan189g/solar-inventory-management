import re

def patch_rest():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # Sales View (Sales Register)
    # Search input for sales is usually `v-model="saleSearch"`
    sales_search_html = '<input type="text" class="form-control form-control-sm" placeholder="Search sales..."'
    sales_reg_btn = """
                    <div class="d-flex gap-2 me-2">
                        <button class="btn btn-outline-success btn-sm export-btn" @click="exportTableToCSV('tbl-sales-register', 'Sales_Register.csv')"><i class="bi bi-file-earmark-excel me-1"></i> Export</button>
                        <button class="btn btn-outline-dark btn-sm print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print</button>
                    </div>"""
    content = content.replace(sales_search_html, sales_reg_btn + '\n                        ' + sales_search_html)
    content = content.replace('<th>SALE NO.</th>', '<div class="print-only-header"><h2>Sales Register</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                                <th>SALE NO.</th>', 1)

    # Sale Detail
    sale_print_btn = '<button class="btn btn-outline-dark" onclick="window.print()"><i class="bi bi-printer me-1"></i> Print</button>'
    content = content.replace(sale_print_btn, '<button class="btn btn-outline-dark print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print</button>')
    content = content.replace('<h3>Sale Details</h3>', '<div class="print-only-header"><h2>Sale Details</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                        <h3>Sale Details</h3>')

    # Item Master
    items_search_html = '<input type="text" class="form-control form-control-sm" placeholder="Search items..."'
    items_btn = """
                    <div class="d-flex gap-2 me-2">
                        <button class="btn btn-outline-success btn-sm export-btn" @click="exportTableToCSV('tbl-items', 'Item_Master.csv')"><i class="bi bi-file-earmark-excel me-1"></i> Export</button>
                        <button class="btn btn-outline-dark btn-sm print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print</button>
                    </div>"""
    content = content.replace(items_search_html, items_btn + '\n                        ' + items_search_html)
    content = content.replace('<th>ITEM NAME</th>', '<div class="print-only-header"><h2>Item Master</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                                <th>ITEM NAME</th>', 1)

    # Party Master
    parties_search_html = '<input type="text" class="form-control form-control-sm" placeholder="Search parties..."'
    parties_btn = """
                    <div class="d-flex gap-2 me-2">
                        <button class="btn btn-outline-success btn-sm export-btn" @click="exportTableToCSV('tbl-parties', 'Party_Master.csv')"><i class="bi bi-file-earmark-excel me-1"></i> Export</button>
                        <button class="btn btn-outline-dark btn-sm print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print</button>
                    </div>"""
    content = content.replace(parties_search_html, parties_btn + '\n                        ' + parties_search_html)
    # Add id to table
    content = content.replace('<table class="table table-hover align-middle mb-0">', '<table id="tbl-parties" class="table table-hover align-middle mb-0">', 1)
    content = content.replace('<th>PARTY NAME</th>', '<div class="print-only-header"><h2>Party Master</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                                <th>PARTY NAME</th>', 1)

    # Purchase Details (Purchase View)
    purchase_print_btn = '<button class="btn btn-outline-dark" onclick="window.print()">'
    content = content.replace(purchase_print_btn, '<button class="btn btn-outline-dark print-btn" @click="printPage()">')
    content = content.replace('<h3>Purchase Details</h3>', '<div class="print-only-header"><h2>Purchase Details</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                        <h3>Purchase Details</h3>')
    
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Final replacements done")

if __name__ == '__main__':
    patch_rest()
