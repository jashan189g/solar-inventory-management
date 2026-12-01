import os
import re

def patch_frontend():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update Phase 1 text to Phase 2
    content = content.replace('Phase 1 &bull; Office Edition', 'Phase 2 &bull; Office Edition')

    # 2. Add Sidebar Navigation
    nav_sales = """
            <a class="nav-link-btn" :class="{active: ['sales', 'new_sale', 'sale_detail'].includes(currentView)}" @click.prevent="navigate('sales')">
                <i class="bi bi-box-arrow-up-right"></i>
                <span>Sales</span>
            </a>
            
            <a class="nav-link-btn" :class="{active: currentView === 'serial_search'}" @click.prevent="navigate('serial_search')">
                <i class="bi bi-search"></i>
                <span>Serial Search</span>
            </a>
"""
    if 'navigate(\'sales\')' not in content:
        content = content.replace(
            '<span>Purchase</span>\n            </a>',
            '<span>Purchase</span>\n            </a>\n' + nav_sales
        )

    # 3. Add Views
    # We will inject them right before `</main>`
    sales_views = open('sales_views.html', 'r', encoding='utf-8').read()
    if 'currentView === \'sales\'' not in content:
        content = content.replace('</main>', sales_views + '\n    </main>')

    # 4. Add JS data and methods
    js_data = """
            // Sales State
            sales: [],
            saleSearch: '',
            selectedSale: null,
            serialSearchQuery: '',
            serialSearchResult: null,
            serialSearchLoading: false,
            
            saleForm: {
                id: null,
                sale_type: 'Customer',
                party_id: null,
                sale_date: new Date().toISOString().split('T')[0],
                invoice_number: '',
                address: '',
                description: '',
                items: [
                    { item_id: null, item_config: null, quantity: 1, raw_serials: '', validated_serials: [] }
                ]
            },
"""
    if 'sales: [],' not in content:
        content = content.replace('// Modals', js_data + '\n            // Modals')

    js_methods = open('sales_js.txt', 'r', encoding='utf-8').read()
    if 'fetchSales()' not in content:
        content = content.replace('// ---------- Purchase Details Operations ----------', js_methods + '\n        // ---------- Purchase Details Operations ----------')

    # Add fetchSales to mounted
    if 'this.fetchSales();' not in content:
        content = content.replace('this.fetchPurchases();', 'this.fetchPurchases();\n        this.fetchSales();')

    # Add kit type to add item modal form default
    if "item_type: 'Panel'," in content:
        pass # Not necessary to change default but we should allow Kit in the dropdown if not already there

    # Update Item Master modal dropdown to allow Kit
    if 'value="Kit"' not in content:
        content = content.replace(
            '<option value="Inverter">Inverter</option>',
            '<option value="Inverter">Inverter</option>\n                                    <option value="Kit">Kit</option>'
        )
        content = content.replace(
            '<option value="Inverter">Inverters Only</option>',
            '<option value="Inverter">Inverters Only</option>\n                            <option value="Kit">Kits Only</option>'
        )

    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
        
if __name__ == '__main__':
    patch_frontend()
