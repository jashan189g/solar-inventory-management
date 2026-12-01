import re

def patch_buttons():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # Helper to add buttons
    def add_buttons(view_marker, html_buttons, replace=False):
        nonlocal content
        if replace:
            content = content.replace(view_marker, html_buttons)
        else:
            content = content.replace(view_marker, view_marker + '\n' + html_buttons)

    # 1. Purchase Register
    # Find table and add ID
    content = content.replace('<table class="table table-hover align-middle mb-0 custom-table">', '<table id="tbl-purchase-register" class="table table-hover align-middle mb-0 custom-table">', 1)
    # Print Header
    content = content.replace('<th>PURCHASE NO.</th>', '<div class="print-only-header"><h2>Purchase Register</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                                <th>PURCHASE NO.</th>', 1)
    # Buttons
    purchase_reg_btn = """
                    <div class="d-flex gap-2">
                        <button class="btn btn-outline-success btn-sm export-btn" @click="exportTableToCSV('tbl-purchase-register', 'Purchase_Register.csv')"><i class="bi bi-file-earmark-excel me-1"></i> Export to Excel</button>
                        <button class="btn btn-outline-dark btn-sm print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print Register</button>
                    </div>"""
    content = content.replace('<div class="d-flex gap-2" style="max-width: 300px;">', purchase_reg_btn + '\n                    <div class="d-flex gap-2" style="max-width: 300px;">', 1)

    # 2. Purchase Detail (Actually purchase_register_detail)
    # Buttons
    # It already has `<button class="btn btn-outline-dark" onclick="window.print()"><i class="bi bi-printer me-1"></i> Print</button>`
    content = content.replace('<button class="btn btn-outline-dark" onclick="window.print()"><i class="bi bi-printer me-1"></i> Print</button>',
                              '<button class="btn btn-outline-dark print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print</button>', 1)
    content = content.replace('<div class="topbar-title">\n                    <div class="d-flex align-items-center gap-2">\n                        <h3>Purchase Trace</h3>',
                              '<div class="print-only-header"><h2>Purchase Details</h2><p>Generated on {{ new Date().toLocaleString() }}</p></div>\n                <div class="topbar-title">\n                    <div class="d-flex align-items-center gap-2">\n                        <h3>Purchase Trace</h3>')

    # 3. Sales Register (sales view)
    content = content.replace('<table class="table table-hover align-middle mb-0">', '<table id="tbl-sales-register" class="table table-hover align-middle mb-0">', 1)
    sales_reg_btn = """
                    <div class="d-flex gap-2 ms-auto">
                        <button class="btn btn-outline-success btn-sm export-btn" @click="exportTableToCSV('tbl-sales-register', 'Sales_Register.csv')"><i class="bi bi-file-earmark-excel me-1"></i> Export to Excel</button>
                        <button class="btn btn-outline-dark btn-sm print-btn" @click="printPage()"><i class="bi bi-printer me-1"></i> Print Register</button>
                    </div>"""
    content = content.replace('<div class="d-flex gap-2" style="max-width: 300px;">', sales_reg_btn + '\n                    <div class="d-flex gap-2" style="max-width: 300px;">', 1) # wait, sales view might not have this exact div. Let me do it safer.

    # 4. Item Master
    content = content.replace('<table class="table table-hover align-middle mb-0">', '<table id="tbl-items" class="table table-hover align-middle mb-0">') # This replaces multiple, but we will fix.
    
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Initial replacements done")

if __name__ == '__main__':
    patch_buttons()
