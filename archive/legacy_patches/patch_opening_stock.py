"""Add Opening Stock feature to purchase form."""

html = open('templates/index.html', 'r', encoding='utf-8').read()

# ── 1. Topbar: add opening stock toggle and update titles ──────────────────
old_topbar = '''        <div v-if="currentView === 'new_purchase'">
            <div class="topbar">
                <div class="topbar-title">
                    <h3>{{ purchaseForm.id ? 'Edit Purchase' : 'New Purchase' }}</h3>
                    <p>{{ purchaseForm.id ? 'Modify inward consignment details' : 'Record inward consignment of solar panels and inverters' }}</p>
                </div>
                <div>
                    <button class="btn btn-outline-secondary" @click="navigate('purchases')">
                        <i class="bi bi-arrow-left me-1"></i> Back to Purchase List
                    </button>
                </div>
            </div>'''

new_topbar = '''        <div v-if="currentView === 'new_purchase'">
            <div class="topbar">
                <div class="topbar-title">
                    <h3>
                        <span v-if="purchaseForm.is_opening_stock" class="badge bg-warning text-dark me-2" style="font-size:0.7em;vertical-align:middle;">OPENING STOCK</span>
                        {{ purchaseForm.id ? 'Edit Purchase' : (purchaseForm.is_opening_stock ? 'Opening Stock Entry' : 'New Purchase') }}
                    </h3>
                    <p>{{ purchaseForm.is_opening_stock ? 'Add panels/inverters purchased in previous years to your current stock' : (purchaseForm.id ? 'Modify inward consignment details' : 'Record inward consignment of solar panels and inverters') }}</p>
                </div>
                <div class="d-flex gap-2 align-items-center">
                    <div class="form-check form-switch d-flex align-items-center gap-2 m-0 p-0" style="padding-left:0 !important">
                        <input class="form-check-input ms-0" type="checkbox" role="switch" id="openingStockSwitch"
                            v-model="purchaseForm.is_opening_stock"
                            @change="onOpeningStockToggle"
                            style="width:40px;height:22px;cursor:pointer;">
                        <label class="form-check-label fw-semibold small" for="openingStockSwitch" style="cursor:pointer;">
                            <i class="bi bi-archive me-1"></i>Opening Stock
                        </label>
                    </div>
                    <button class="btn btn-outline-secondary" @click="navigate('purchases')">
                        <i class="bi bi-arrow-left me-1"></i> Back to Purchase List
                    </button>
                </div>
            </div>'''

if old_topbar in html:
    html = html.replace(old_topbar, new_topbar)
    print('[1] Topbar updated with Opening Stock toggle')
else:
    print('[1] WARN: Topbar not found')

# ── 2. Opening Stock banner (after form card header, before body) ──────────
old_card_header = '''                <div class="app-card-header bg-light">
                    <h6 class="m-0 fw-bold text-dark">
                        <i class="bi bi-receipt-cutoff me-1 text-primary"></i> Purchase Header
                    </h6>
                    <span class="badge bg-info-subtle text-info-emphasis border">Auto-Generated Purchase Number</span>
                </div>
                <div class="app-card-body">
                    <div class="row g-3">'''

new_card_header = '''                <div class="app-card-header" :class="purchaseForm.is_opening_stock ? 'bg-warning bg-opacity-10' : 'bg-light'">
                    <h6 class="m-0 fw-bold text-dark">
                        <i class="bi bi-receipt-cutoff me-1 text-primary"></i>
                        {{ purchaseForm.is_opening_stock ? 'Opening Stock Header' : 'Purchase Header' }}
                    </h6>
                    <span class="badge bg-info-subtle text-info-emphasis border">Auto-Generated Purchase Number</span>
                </div>
                <!-- Opening Stock Info Banner -->
                <div v-if="purchaseForm.is_opening_stock" class="alert alert-warning m-3 mb-0 py-2 px-3" style="border-radius:8px;">
                    <i class="bi bi-info-circle-fill me-2"></i>
                    <strong>Opening Stock Mode:</strong> Use this to enter panels &amp; inverters purchased in previous years.
                    Supplier and Invoice fields are <strong>optional</strong>. Set the actual purchase date for your records.
                </div>
                <div class="app-card-body">
                    <div class="row g-3">'''

if old_card_header in html:
    html = html.replace(old_card_header, new_card_header)
    print('[2] Card header updated with Opening Stock banner')
else:
    print('[2] WARN: Card header not found')

# ── 3. Make supplier optional label when opening stock ──────────────────────
old_supplier_label = '''                        <div class="col-md-6">
                            <label class="form-label fw-semibold small text-secondary">Supplier <span class="text-danger">*</span></label>
                            <select class="form-select" v-model="purchaseForm.supplier_id">
                                <option :value="null">-- Select Supplier --</option>'''

new_supplier_label = '''                        <div class="col-md-6">
                            <label class="form-label fw-semibold small text-secondary">
                                Supplier
                                <span class="text-danger" v-if="!purchaseForm.is_opening_stock">*</span>
                                <span class="badge bg-secondary ms-1" v-if="purchaseForm.is_opening_stock">Optional</span>
                            </label>
                            <select class="form-select" v-model="purchaseForm.supplier_id">
                                <option :value="null">-- {{ purchaseForm.is_opening_stock ? 'No Supplier (Opening Stock)' : 'Select Supplier' }} --</option>'''

if old_supplier_label in html:
    html = html.replace(old_supplier_label, new_supplier_label)
    print('[3] Supplier label updated as optional for opening stock')
else:
    print('[3] WARN: Supplier label not found')

# ── 4. Description hint for opening stock ──────────────────────────────────
old_desc = '''                        <div class="col-md-6">
                            <label class="form-label fw-semibold small text-secondary">Description / Remarks</label>
                            <input type="text" class="form-control" placeholder="e.g. Phase 1 Warehouse Batch" v-model="purchaseForm.description">
                        </div>'''

new_desc = '''                        <div class="col-md-6">
                            <label class="form-label fw-semibold small text-secondary">Description / Remarks</label>
                            <input type="text" class="form-control"
                                :placeholder="purchaseForm.is_opening_stock ? 'e.g. Opening Stock FY 2023-24' : 'e.g. Phase 1 Warehouse Batch'"
                                v-model="purchaseForm.description">
                        </div>'''

if old_desc in html:
    html = html.replace(old_desc, new_desc)
    print('[4] Description placeholder updated')
else:
    print('[4] WARN: Description field not found')

open('templates/index.html', 'w', encoding='utf-8').write(html)
print('HTML saved.')

# ── 5. Patch Vue data: add is_opening_stock to purchaseForm ──────────────
app_data_old = '''                    raw_serials: '',
                        parsedSerials: [],
                        serialsParsed: false,
                        bulkWatt: '',
                        bulkModel: '',
                        bulkCapacity: ''
                    }
                ]
            };
        },
        addPurchaseItemRow() {'''

# We need to add is_opening_stock to the top-level purchaseForm, not the items.
# Let me find the resetPurchaseForm function and add it there.

app_py = open('templates/index.html', 'r', encoding='utf-8').read()

old_reset = '''        resetPurchaseForm() {
            this.purchaseForm = {
                id: null,
                supplier_id: this.supplierOptions.length > 0 ? this.supplierOptions[0].id : null,
                purchase_date: new Date().toISOString().split('T')[0],
                invoice_number: '',
                do_number: '',
                description: '','''

new_reset = '''        resetPurchaseForm() {
            this.purchaseForm = {
                id: null,
                is_opening_stock: false,
                supplier_id: this.supplierOptions.length > 0 ? this.supplierOptions[0].id : null,
                purchase_date: new Date().toISOString().split('T')[0],
                invoice_number: '',
                do_number: '',
                description: '','''

if old_reset in app_py:
    app_py = app_py.replace(old_reset, new_reset)
    print('[5] resetPurchaseForm: is_opening_stock added')
else:
    print('[5] WARN: resetPurchaseForm not found')

# ── 6. Add onOpeningStockToggle method ──────────────────────────────────────
old_parse = '''        parseSerials(pItem) {'''
new_parse = '''        onOpeningStockToggle() {
            if (this.purchaseForm.is_opening_stock) {
                this.purchaseForm.supplier_id = null;
                if (!this.purchaseForm.description) {
                    const yr = new Date().getFullYear();
                    this.purchaseForm.description = `Opening Stock FY ${yr-1}-${String(yr).slice(-2)}`;
                }
            }
        },
        parseSerials(pItem) {'''

if old_parse in app_py:
    app_py = app_py.replace(old_parse, new_parse)
    print('[6] onOpeningStockToggle method added')
else:
    print('[6] WARN: parseSerials method not found')

# ── 7. Fix savePurchase: skip supplier check for opening stock ──────────────
old_supplier_check = '''            // 1. Supplier is required
            if (!this.purchaseForm.supplier_id) {
                return alert('Please select a Supplier.');
            }'''

new_supplier_check = '''            // 1. Supplier is required (optional for Opening Stock)
            if (!this.purchaseForm.supplier_id && !this.purchaseForm.is_opening_stock) {
                return alert('Please select a Supplier.');
            }'''

if old_supplier_check in app_py:
    app_py = app_py.replace(old_supplier_check, new_supplier_check)
    print('[7] savePurchase: supplier check updated for opening stock')
else:
    print('[7] WARN: supplier check not found')

# ── 8. Send is_opening_stock in payload ─────────────────────────────────────
old_post_payload = '''                    res = await axios.post('/api/purchases', {
                        supplier_id: this.purchaseForm.supplier_id,
                        purchase_date: this.purchaseForm.purchase_date,
                        invoice_number: this.purchaseForm.invoice_number,
                        do_number: this.purchaseForm.do_number,
                        description: this.purchaseForm.description,
                        items: payloadItems
                    });'''

new_post_payload = '''                    res = await axios.post('/api/purchases', {
                        supplier_id: this.purchaseForm.supplier_id,
                        purchase_date: this.purchaseForm.purchase_date,
                        invoice_number: this.purchaseForm.invoice_number,
                        do_number: this.purchaseForm.do_number,
                        description: this.purchaseForm.description,
                        is_opening_stock: this.purchaseForm.is_opening_stock || false,
                        items: payloadItems
                    });'''

if old_post_payload in app_py:
    app_py = app_py.replace(old_post_payload, new_post_payload)
    print('[8] POST payload: is_opening_stock added')
else:
    print('[8] WARN: POST payload not found')

open('templates/index.html', 'w', encoding='utf-8').write(app_py)
print('HTML saved (methods pass).')
print()
print('Now patching app.py backend...')
