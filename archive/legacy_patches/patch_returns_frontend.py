"""
Frontend patch: Returns & Replacements UI.
Adds sidebar nav, Vue state, methods, and HTML views.
"""
import re

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # ── 1. SIDEBAR NAV ─────────────────────────────────────────────
    sidebar_links = """            <div class="nav-section-title">Returns</div>
            <a class="nav-link-btn" :class="{active: currentView === 'returns'}" @click.prevent="navigate('returns')">
                <i class="bi bi-arrow-return-left"></i>
                <span>Returns & Damage</span>
            </a>"""

    if "navigate('returns')" not in content:
        content = content.replace('<div class="nav-section-title">Tools</div>',
                                  sidebar_links + '\n            <div class="nav-section-title">Tools</div>')
        print("[1] Sidebar injected")

    # ── 2. VUE DATA ─────────────────────────────────────────────────
    vue_data = """
            returnsTab: 'customer_returns',
            customerReturns: [],
            stockDamages: [],
            supplierReplacements: [],
            customerReplacements: [],
            returnsStats: {customer_returns:0, stock_damages:0, supplier_replacements:0, customer_replacements:0},
            serialHistory: null,
            serialHistorySerial: '',
            crForm: {return_date:'', customer_id:null, sale_id:null, invoice_number:'', item_id:null, serial_number:'', quantity:1, reason:'', description:'', condition:'Damaged', action_required:'Replacement'},
            sdForm: {damage_date:'', item_id:null, serial_number:'', quantity:1, location:'Godown', reason:'', description:'', supplier_replacement_required:'No'},
            srpForm: {replacement_date:'', supplier_id:null, item_id:null, original_serial:'', new_serial:'', reference_number:'', reason:'', description:''},
            crpForm: {replacement_date:'', customer_id:null, sale_id:null, item_id:null, returned_serial:'', new_serial:'', supplier_id:null, supplier_reference:'', reason:'', description:''},
            showReturnForm: false,
            showDamageForm: false,
            showSrpForm: false,
            showCrpForm: false,
"""

    if "returnsTab:" not in content:
        content = content.replace("companyList: [],", "companyList: []," + vue_data)
        print("[2] Vue data injected")

    # ── 3. NAVIGATE ─────────────────────────────────────────────────
    nav_block = """            } else if (view === 'returns') {
                this.fetchCustomerReturns();
                this.fetchStockDamages();
                this.fetchSupplierReplacements();
                this.fetchCustomerReplacements();
                this.fetchReturnsStats();"""

    if "view === 'returns'" not in content:
        content = content.replace("} else if (view === 'reports') {",
                                  nav_block + "\n            } else if (view === 'reports') {")
        print("[3] Navigate injected")

    # ── 4. VUE METHODS ──────────────────────────────────────────────
    vue_methods = """
        async fetchCustomerReturns() {
            try { const r = await axios.get('/api/customer-returns'); this.customerReturns = r.data; } catch(e) { console.error(e); }
        },
        async fetchStockDamages() {
            try { const r = await axios.get('/api/stock-damages'); this.stockDamages = r.data; } catch(e) { console.error(e); }
        },
        async fetchSupplierReplacements() {
            try { const r = await axios.get('/api/supplier-replacements'); this.supplierReplacements = r.data; } catch(e) { console.error(e); }
        },
        async fetchCustomerReplacements() {
            try { const r = await axios.get('/api/customer-replacements'); this.customerReplacements = r.data; } catch(e) { console.error(e); }
        },
        async fetchReturnsStats() {
            try { const r = await axios.get('/api/returns/stats'); this.returnsStats = r.data; } catch(e) { console.error(e); }
        },
        async fetchSerialHistory(serial) {
            if (!serial) return;
            try { const r = await axios.get('/api/serial-history/' + encodeURIComponent(serial)); this.serialHistory = r.data; } catch(e) { console.error(e); this.serialHistory = null; }
        },
        resetCrForm() {
            this.crForm = {return_date: new Date().toISOString().split('T')[0], customer_id:null, sale_id:null, invoice_number:'', item_id:null, serial_number:'', quantity:1, reason:'', description:'', condition:'Damaged', action_required:'Replacement'};
            this.showReturnForm = true;
        },
        resetSdForm() {
            this.sdForm = {damage_date: new Date().toISOString().split('T')[0], item_id:null, serial_number:'', quantity:1, location:'Godown', reason:'', description:'', supplier_replacement_required:'No'};
            this.showDamageForm = true;
        },
        resetSrpForm() {
            this.srpForm = {replacement_date: new Date().toISOString().split('T')[0], supplier_id:null, item_id:null, original_serial:'', new_serial:'', reference_number:'', reason:'', description:''};
            this.showSrpForm = true;
        },
        resetCrpForm() {
            this.crpForm = {replacement_date: new Date().toISOString().split('T')[0], customer_id:null, sale_id:null, item_id:null, returned_serial:'', new_serial:'', supplier_id:null, supplier_reference:'', reason:'', description:''};
            this.showCrpForm = true;
        },
        async submitCustomerReturn() {
            if (!this.crForm.customer_id || !this.crForm.item_id) { this.showToast('Fill required fields', 'error'); return; }
            try { await axios.post('/api/customer-returns', this.crForm); this.showToast('Customer Return saved', 'success'); this.showReturnForm=false; this.fetchCustomerReturns(); this.fetchReturnsStats(); } catch(e) { this.showToast('Error saving return', 'error'); }
        },
        async submitStockDamage() {
            if (!this.sdForm.item_id) { this.showToast('Select an item', 'error'); return; }
            try { await axios.post('/api/stock-damages', this.sdForm); this.showToast('Stock Damage saved', 'success'); this.showDamageForm=false; this.fetchStockDamages(); this.fetchReturnsStats(); } catch(e) { this.showToast('Error saving damage', 'error'); }
        },
        async submitSupplierReplacement() {
            if (!this.srpForm.supplier_id || !this.srpForm.new_serial) { this.showToast('Fill required fields', 'error'); return; }
            try { await axios.post('/api/supplier-replacements', this.srpForm); this.showToast('Supplier Replacement saved', 'success'); this.showSrpForm=false; this.fetchSupplierReplacements(); this.fetchReturnsStats(); } catch(e) { this.showToast('Error saving replacement', 'error'); }
        },
        async submitCustomerReplacement() {
            if (!this.crpForm.customer_id || !this.crpForm.new_serial) { this.showToast('Fill required fields', 'error'); return; }
            try { await axios.post('/api/customer-replacements', this.crpForm); this.showToast('Customer Replacement saved', 'success'); this.showCrpForm=false; this.fetchCustomerReplacements(); this.fetchReturnsStats(); } catch(e) { this.showToast('Error saving replacement', 'error'); }
        },
"""

    if "fetchCustomerReturns()" not in content:
        content = content.replace("async fetchReports() {", vue_methods + "\n        async fetchReports() {")
        print("[4] Vue methods injected")

    # ── 5. HTML VIEW ────────────────────────────────────────────────
    html_view = """
        <!-- RETURNS & REPLACEMENTS VIEW -->
        <div v-if="currentView === 'returns'">
            <div class="topbar d-print-none">
                <div class="d-flex align-items-center gap-3">
                    <h4 class="m-0 fw-bold text-dark">Returns & Replacements</h4>
                </div>
            </div>
            <div class="container-fluid px-4 py-4 pb-5">

                <!-- Stats -->
                <div class="row g-3 mb-4">
                    <div class="col-md-3"><div class="p-3 bg-white shadow-sm rounded-3 border text-center"><h6 class="text-muted mb-1">Customer Returns</h6><h4 class="fw-bold text-warning mb-0">{{ returnsStats.customer_returns }}</h4></div></div>
                    <div class="col-md-3"><div class="p-3 bg-white shadow-sm rounded-3 border text-center"><h6 class="text-muted mb-1">Stock Damaged</h6><h4 class="fw-bold text-danger mb-0">{{ returnsStats.stock_damages }}</h4></div></div>
                    <div class="col-md-3"><div class="p-3 bg-white shadow-sm rounded-3 border text-center"><h6 class="text-muted mb-1">Supplier Replacements</h6><h4 class="fw-bold text-primary mb-0">{{ returnsStats.supplier_replacements }}</h4></div></div>
                    <div class="col-md-3"><div class="p-3 bg-white shadow-sm rounded-3 border text-center"><h6 class="text-muted mb-1">Customer Replacements</h6><h4 class="fw-bold text-success mb-0">{{ returnsStats.customer_replacements }}</h4></div></div>
                </div>

                <!-- Tabs -->
                <ul class="nav nav-tabs mb-4">
                    <li class="nav-item"><a class="nav-link" :class="{active: returnsTab==='customer_returns'}" href="#" @click.prevent="returnsTab='customer_returns'">Customer Returns</a></li>
                    <li class="nav-item"><a class="nav-link" :class="{active: returnsTab==='stock_damages'}" href="#" @click.prevent="returnsTab='stock_damages'">Stock Damage</a></li>
                    <li class="nav-item"><a class="nav-link" :class="{active: returnsTab==='supplier_rep'}" href="#" @click.prevent="returnsTab='supplier_rep'">Supplier Replacements</a></li>
                    <li class="nav-item"><a class="nav-link" :class="{active: returnsTab==='customer_rep'}" href="#" @click.prevent="returnsTab='customer_rep'">Customer Replacements</a></li>
                    <li class="nav-item"><a class="nav-link" :class="{active: returnsTab==='serial_history'}" href="#" @click.prevent="returnsTab='serial_history'">Serial History</a></li>
                </ul>

                <!-- ═══ CUSTOMER RETURNS TAB ═══ -->
                <div v-if="returnsTab==='customer_returns'">
                    <div class="d-flex justify-content-between mb-3">
                        <h5 class="fw-bold">Customer Returns</h5>
                        <button class="btn btn-warning fw-semibold" @click="resetCrForm()"><i class="bi bi-plus-lg me-1"></i> New Customer Return</button>
                    </div>
                    <!-- Form -->
                    <div v-if="showReturnForm" class="card border-0 shadow-sm mb-4" style="border-radius:12px;">
                        <div class="card-body">
                            <h6 class="fw-bold mb-3">New Customer Return</h6>
                            <div class="row g-3">
                                <div class="col-md-3"><label class="form-label small fw-semibold">Return Date *</label><input type="date" class="form-control" v-model="crForm.return_date"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Customer *</label><select class="form-select" v-model="crForm.customer_id"><option :value="null">Select</option><option v-for="p in parties.filter(x=>x.party_type==='Customer')" :key="p.id" :value="p.id">{{ p.party_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Original Sale</label><select class="form-select" v-model="crForm.sale_id"><option :value="null">None</option><option v-for="s in sales" :key="s.id" :value="s.id">{{ s.sale_number }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Invoice No.</label><input type="text" class="form-control" v-model="crForm.invoice_number"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Item *</label><select class="form-select" v-model="crForm.item_id"><option :value="null">Select</option><option v-for="it in items" :key="it.id" :value="it.id">{{ it.item_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Serial Number</label><input type="text" class="form-control" v-model="crForm.serial_number" placeholder="If serial tracked"></div>
                                <div class="col-md-2"><label class="form-label small fw-semibold">Quantity</label><input type="number" class="form-control" v-model.number="crForm.quantity" min="1"></div>
                                <div class="col-md-4"><label class="form-label small fw-semibold">Reason</label><input type="text" class="form-control" v-model="crForm.reason" placeholder="e.g. Panel broken"></div>
                                <div class="col-md-4"><label class="form-label small fw-semibold">Description</label><input type="text" class="form-control" v-model="crForm.description"></div>
                                <div class="col-md-2"><label class="form-label small fw-semibold">Condition</label><select class="form-select" v-model="crForm.condition"><option>Damaged</option><option>Faulty</option><option>Other</option></select></div>
                                <div class="col-md-2"><label class="form-label small fw-semibold">Action</label><select class="form-select" v-model="crForm.action_required"><option>Replacement</option><option>Refund</option><option>Repair</option></select></div>
                            </div>
                            <div class="mt-3 d-flex gap-2">
                                <button class="btn btn-warning fw-semibold" @click="submitCustomerReturn()"><i class="bi bi-check-lg me-1"></i> Save Return</button>
                                <button class="btn btn-light border" @click="showReturnForm=false">Cancel</button>
                            </div>
                        </div>
                    </div>
                    <!-- Table -->
                    <div class="card border-0 shadow-sm" style="border-radius:12px;">
                        <div class="card-body p-0"><div class="table-responsive"><table class="table table-hover align-middle mb-0">
                            <thead class="table-light"><tr><th class="ps-4">Return No.</th><th>Date</th><th>Customer</th><th>Item</th><th>Serial</th><th>Qty</th><th>Reason</th><th>Condition</th><th>Status</th></tr></thead>
                            <tbody>
                                <tr v-if="customerReturns.length===0"><td colspan="9" class="text-center text-muted py-4">No customer returns</td></tr>
                                <tr v-for="(cr, idx) in customerReturns" :key="idx">
                                    <td class="ps-4 fw-semibold">{{ cr.return_number }}</td><td>{{ formatDateDisplay(cr.return_date) }}</td><td>{{ cr.customer_name }}</td><td>{{ cr.item_name }}</td><td>{{ cr.serial_number || '-' }}</td><td>{{ cr.quantity }}</td><td>{{ cr.reason }}</td><td><span class="badge bg-warning text-dark">{{ cr.condition }}</span></td><td><span class="badge bg-danger">{{ cr.status }}</span></td>
                                </tr>
                            </tbody>
                        </table></div></div>
                    </div>
                </div>

                <!-- ═══ STOCK DAMAGE TAB ═══ -->
                <div v-if="returnsTab==='stock_damages'">
                    <div class="d-flex justify-content-between mb-3">
                        <h5 class="fw-bold">Stock Damage</h5>
                        <button class="btn btn-danger fw-semibold" @click="resetSdForm()"><i class="bi bi-plus-lg me-1"></i> New Stock Damage</button>
                    </div>
                    <div v-if="showDamageForm" class="card border-0 shadow-sm mb-4" style="border-radius:12px;">
                        <div class="card-body">
                            <h6 class="fw-bold mb-3">New Stock Damage</h6>
                            <div class="row g-3">
                                <div class="col-md-3"><label class="form-label small fw-semibold">Damage Date *</label><input type="date" class="form-control" v-model="sdForm.damage_date"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Item *</label><select class="form-select" v-model="sdForm.item_id"><option :value="null">Select</option><option v-for="it in items" :key="it.id" :value="it.id">{{ it.item_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Serial Number</label><input type="text" class="form-control" v-model="sdForm.serial_number" placeholder="If serial tracked"></div>
                                <div class="col-md-1"><label class="form-label small fw-semibold">Qty</label><input type="number" class="form-control" v-model.number="sdForm.quantity" min="1"></div>
                                <div class="col-md-2"><label class="form-label small fw-semibold">Location</label><select class="form-select" v-model="sdForm.location"><option>Godown</option><option>Warehouse</option><option>Transit</option><option>Site</option></select></div>
                                <div class="col-md-4"><label class="form-label small fw-semibold">Reason</label><input type="text" class="form-control" v-model="sdForm.reason" placeholder="e.g. Broken during handling"></div>
                                <div class="col-md-4"><label class="form-label small fw-semibold">Description</label><input type="text" class="form-control" v-model="sdForm.description"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Supplier Replacement?</label><select class="form-select" v-model="sdForm.supplier_replacement_required"><option>No</option><option>Yes</option></select></div>
                            </div>
                            <div class="mt-3 d-flex gap-2">
                                <button class="btn btn-danger fw-semibold" @click="submitStockDamage()"><i class="bi bi-check-lg me-1"></i> Save Damage</button>
                                <button class="btn btn-light border" @click="showDamageForm=false">Cancel</button>
                            </div>
                        </div>
                    </div>
                    <div class="card border-0 shadow-sm" style="border-radius:12px;">
                        <div class="card-body p-0"><div class="table-responsive"><table class="table table-hover align-middle mb-0">
                            <thead class="table-light"><tr><th class="ps-4">Damage No.</th><th>Date</th><th>Item</th><th>Serial</th><th>Qty</th><th>Location</th><th>Reason</th><th>Supplier Rep.</th><th>Status</th></tr></thead>
                            <tbody>
                                <tr v-if="stockDamages.length===0"><td colspan="9" class="text-center text-muted py-4">No stock damages</td></tr>
                                <tr v-for="(sd, idx) in stockDamages" :key="idx">
                                    <td class="ps-4 fw-semibold">{{ sd.damage_number }}</td><td>{{ formatDateDisplay(sd.damage_date) }}</td><td>{{ sd.item_name }}</td><td>{{ sd.serial_number || '-' }}</td><td>{{ sd.quantity }}</td><td>{{ sd.location }}</td><td>{{ sd.reason }}</td><td>{{ sd.supplier_replacement_required }}</td><td><span class="badge bg-danger">{{ sd.status }}</span></td>
                                </tr>
                            </tbody>
                        </table></div></div>
                    </div>
                </div>

                <!-- ═══ SUPPLIER REPLACEMENTS TAB ═══ -->
                <div v-if="returnsTab==='supplier_rep'">
                    <div class="d-flex justify-content-between mb-3">
                        <h5 class="fw-bold">Supplier Replacements</h5>
                        <button class="btn btn-primary fw-semibold" @click="resetSrpForm()"><i class="bi bi-plus-lg me-1"></i> New Supplier Replacement</button>
                    </div>
                    <div v-if="showSrpForm" class="card border-0 shadow-sm mb-4" style="border-radius:12px;">
                        <div class="card-body">
                            <h6 class="fw-bold mb-3">New Supplier Replacement</h6>
                            <div class="row g-3">
                                <div class="col-md-3"><label class="form-label small fw-semibold">Date *</label><input type="date" class="form-control" v-model="srpForm.replacement_date"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Supplier *</label><select class="form-select" v-model="srpForm.supplier_id"><option :value="null">Select</option><option v-for="p in parties.filter(x=>x.party_type==='Supplier')" :key="p.id" :value="p.id">{{ p.party_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Item *</label><select class="form-select" v-model="srpForm.item_id"><option :value="null">Select</option><option v-for="it in items" :key="it.id" :value="it.id">{{ it.item_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Original Damaged Serial</label><input type="text" class="form-control" v-model="srpForm.original_serial"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">New Replacement Serial *</label><input type="text" class="form-control" v-model="srpForm.new_serial"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">DO/Reference No.</label><input type="text" class="form-control" v-model="srpForm.reference_number"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Reason</label><input type="text" class="form-control" v-model="srpForm.reason"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Description</label><input type="text" class="form-control" v-model="srpForm.description"></div>
                            </div>
                            <div class="mt-3 d-flex gap-2">
                                <button class="btn btn-primary fw-semibold" @click="submitSupplierReplacement()"><i class="bi bi-check-lg me-1"></i> Save</button>
                                <button class="btn btn-light border" @click="showSrpForm=false">Cancel</button>
                            </div>
                        </div>
                    </div>
                    <div class="card border-0 shadow-sm" style="border-radius:12px;">
                        <div class="card-body p-0"><div class="table-responsive"><table class="table table-hover align-middle mb-0">
                            <thead class="table-light"><tr><th class="ps-4">Rep. No.</th><th>Date</th><th>Supplier</th><th>Item</th><th>Old Serial</th><th>New Serial</th><th>Reference</th><th>Status</th></tr></thead>
                            <tbody>
                                <tr v-if="supplierReplacements.length===0"><td colspan="8" class="text-center text-muted py-4">No supplier replacements</td></tr>
                                <tr v-for="(sr, idx) in supplierReplacements" :key="idx">
                                    <td class="ps-4 fw-semibold">{{ sr.replacement_number }}</td><td>{{ formatDateDisplay(sr.replacement_date) }}</td><td>{{ sr.supplier_name }}</td><td>{{ sr.item_name }}</td><td>{{ sr.original_serial || '-' }}</td><td class="fw-bold text-success">{{ sr.new_serial }}</td><td>{{ sr.reference_number || '-' }}</td><td><span class="badge bg-success">{{ sr.status }}</span></td>
                                </tr>
                            </tbody>
                        </table></div></div>
                    </div>
                </div>

                <!-- ═══ CUSTOMER REPLACEMENTS TAB ═══ -->
                <div v-if="returnsTab==='customer_rep'">
                    <div class="d-flex justify-content-between mb-3">
                        <h5 class="fw-bold">Customer Replacements</h5>
                        <button class="btn btn-success fw-semibold" @click="resetCrpForm()"><i class="bi bi-plus-lg me-1"></i> New Customer Replacement</button>
                    </div>
                    <div v-if="showCrpForm" class="card border-0 shadow-sm mb-4" style="border-radius:12px;">
                        <div class="card-body">
                            <h6 class="fw-bold mb-3">New Customer Replacement</h6>
                            <div class="row g-3">
                                <div class="col-md-3"><label class="form-label small fw-semibold">Date *</label><input type="date" class="form-control" v-model="crpForm.replacement_date"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Customer *</label><select class="form-select" v-model="crpForm.customer_id"><option :value="null">Select</option><option v-for="p in parties.filter(x=>x.party_type==='Customer')" :key="p.id" :value="p.id">{{ p.party_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Original Sale</label><select class="form-select" v-model="crpForm.sale_id"><option :value="null">None</option><option v-for="s in sales" :key="s.id" :value="s.id">{{ s.sale_number }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Item *</label><select class="form-select" v-model="crpForm.item_id"><option :value="null">Select</option><option v-for="it in items" :key="it.id" :value="it.id">{{ it.item_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Returned/Damaged Serial</label><input type="text" class="form-control" v-model="crpForm.returned_serial"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">New Replacement Serial *</label><input type="text" class="form-control" v-model="crpForm.new_serial"></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Supplier</label><select class="form-select" v-model="crpForm.supplier_id"><option :value="null">None</option><option v-for="p in parties.filter(x=>x.party_type==='Supplier')" :key="p.id" :value="p.id">{{ p.party_name }}</option></select></div>
                                <div class="col-md-3"><label class="form-label small fw-semibold">Supplier Ref.</label><input type="text" class="form-control" v-model="crpForm.supplier_reference"></div>
                                <div class="col-md-4"><label class="form-label small fw-semibold">Reason</label><input type="text" class="form-control" v-model="crpForm.reason"></div>
                                <div class="col-md-4"><label class="form-label small fw-semibold">Description</label><input type="text" class="form-control" v-model="crpForm.description"></div>
                            </div>
                            <div class="mt-3 d-flex gap-2">
                                <button class="btn btn-success fw-semibold" @click="submitCustomerReplacement()"><i class="bi bi-check-lg me-1"></i> Save</button>
                                <button class="btn btn-light border" @click="showCrpForm=false">Cancel</button>
                            </div>
                        </div>
                    </div>
                    <div class="card border-0 shadow-sm" style="border-radius:12px;">
                        <div class="card-body p-0"><div class="table-responsive"><table class="table table-hover align-middle mb-0">
                            <thead class="table-light"><tr><th class="ps-4">Rep. No.</th><th>Date</th><th>Customer</th><th>Item</th><th>Old Serial</th><th>New Serial</th><th>Supplier</th><th>Status</th></tr></thead>
                            <tbody>
                                <tr v-if="customerReplacements.length===0"><td colspan="8" class="text-center text-muted py-4">No customer replacements</td></tr>
                                <tr v-for="(crp, idx) in customerReplacements" :key="idx">
                                    <td class="ps-4 fw-semibold">{{ crp.replacement_number }}</td><td>{{ formatDateDisplay(crp.replacement_date) }}</td><td>{{ crp.customer_name }}</td><td>{{ crp.item_name }}</td><td>{{ crp.returned_serial || '-' }}</td><td class="fw-bold text-success">{{ crp.new_serial }}</td><td>{{ crp.supplier_name || '-' }}</td><td><span class="badge bg-success">{{ crp.status }}</span></td>
                                </tr>
                            </tbody>
                        </table></div></div>
                    </div>
                </div>

                <!-- ═══ SERIAL HISTORY TAB ═══ -->
                <div v-if="returnsTab==='serial_history'">
                    <h5 class="fw-bold mb-3">Serial Number History</h5>
                    <div class="card border-0 shadow-sm mb-4" style="border-radius:12px;">
                        <div class="card-body">
                            <div class="row g-3 align-items-end">
                                <div class="col-md-6">
                                    <label class="form-label fw-semibold">Enter Serial Number</label>
                                    <input type="text" class="form-control" v-model="serialHistorySerial" placeholder="e.g. DCR540001" @keyup.enter="fetchSerialHistory(serialHistorySerial)">
                                </div>
                                <div class="col-md-3">
                                    <button class="btn btn-primary fw-semibold w-100" @click="fetchSerialHistory(serialHistorySerial)"><i class="bi bi-search me-1"></i> Search</button>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div v-if="serialHistory" class="card border-0 shadow-sm" style="border-radius:12px;">
                        <div class="card-body">
                            <div class="d-flex justify-content-between align-items-center mb-3">
                                <h6 class="fw-bold mb-0">{{ serialHistory.serial }}</h6>
                                <span class="badge fs-6" :class="{'bg-success': serialHistory.status==='Available', 'bg-primary': serialHistory.status==='Sold', 'bg-danger': serialHistory.status.includes('Damaged'), 'bg-warning text-dark': serialHistory.status==='Returned', 'bg-info': serialHistory.status.includes('Replacement')}">{{ serialHistory.status }}</span>
                            </div>
                            <div class="table-responsive"><table class="table table-hover align-middle mb-0">
                                <thead class="table-light"><tr><th class="ps-4">Event</th><th>Reference</th><th>Date</th><th>Party/Location</th><th>Detail</th></tr></thead>
                                <tbody>
                                    <tr v-for="(h, idx) in serialHistory.history" :key="idx">
                                        <td class="ps-4"><span class="badge" :class="{'bg-primary': h.type==='Purchase', 'bg-success': h.type==='Sale', 'bg-danger': h.type.includes('Damage'), 'bg-warning text-dark': h.type.includes('Return'), 'bg-info': h.type.includes('Replacement')}">{{ h.type }}</span></td>
                                        <td class="fw-semibold">{{ h.ref }}</td>
                                        <td>{{ formatDateDisplay(h.date) }}</td>
                                        <td>{{ h.party }}</td>
                                        <td>{{ h.detail }}</td>
                                    </tr>
                                </tbody>
                            </table></div>
                        </div>
                    </div>
                </div>

            </div>
        </div>
"""

    if "<!-- RETURNS & REPLACEMENTS VIEW -->" not in content:
        content = content.replace("<!-- REPORTS VIEW -->",
                                  html_view + "\n        <!-- REPORTS VIEW -->")
        print("[5] HTML view injected")

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend patch complete.")

if __name__ == '__main__':
    patch()
