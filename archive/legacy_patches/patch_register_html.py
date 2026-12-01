import re

def patch_html():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Sidebar Link
    sidebar_link = """
            <a class="nav-link-btn" :class="{active: ['purchase_register', 'purchase_register_detail'].includes(currentView)}" @click.prevent="navigate('purchase_register')">
                <i class="bi bi-journal-text"></i>
                <span>Purchase Register</span>
            </a>"""
    
    # insert after Sales link
    sales_link_end = """<i class="bi bi-box-arrow-up-right"></i>
                <span>Sales</span>
            </a>"""
    content = content.replace(sales_link_end, sales_link_end + sidebar_link)

    # 2. Vue Views (HTML)
    vue_views = """
        <!-- ======================================================== -->
        <!-- PURCHASE REGISTER VIEW -->
        <!-- ======================================================== -->
        <div v-if="currentView === 'purchase_register'">
            <div class="topbar">
                <div class="topbar-title">
                    <h3>Purchase Register</h3>
                    <p>Track all purchase records and inventory flow</p>
                </div>
            </div>

            <div class="app-card">
                <div class="app-card-header bg-light d-flex justify-content-between align-items-center">
                    <h6 class="m-0 fw-bold text-dark"><i class="bi bi-table me-1 text-primary"></i> Purchase History</h6>
                    <div class="d-flex gap-2" style="max-width: 300px;">
                        <input type="text" class="form-control form-control-sm" placeholder="Search PO, Supplier, DO, Serial..." 
                               v-model="purchaseRegisterSearch" @keyup.enter="fetchPurchaseRegister">
                        <button class="btn btn-sm btn-primary" @click="fetchPurchaseRegister"><i class="bi bi-search"></i></button>
                    </div>
                </div>
                <div class="app-card-body p-0">
                    <div class="table-responsive">
                        <table class="table table-hover align-middle mb-0 custom-table">
                            <thead class="table-light">
                                <tr>
                                    <th>PURCHASE NO.</th>
                                    <th>DATE</th>
                                    <th>SUPPLIER</th>
                                    <th>INVOICE NUMBER</th>
                                    <th>DO NUMBER</th>
                                    <th class="text-center">PANELS</th>
                                    <th class="text-center">INVERTERS</th>
                                    <th class="text-end">TOTAL QTY</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="pur in purchaseRegisterList" :key="pur.id" class="clickable-row" @click="openPurchaseRegisterDetail(pur.id)">
                                    <td><span class="badge bg-primary bg-opacity-10 text-primary border border-primary-subtle">{{ pur.purchase_number }}</span></td>
                                    <td><strong>{{ pur.formatted_date }}</strong></td>
                                    <td class="fw-semibold text-dark">{{ pur.supplier_name }}</td>
                                    <td>{{ pur.invoice_number || '-' }}</td>
                                    <td>{{ pur.do_number || '-' }}</td>
                                    <td class="text-center"><span class="badge bg-light text-dark border">{{ pur.total_panels }}</span></td>
                                    <td class="text-center"><span class="badge bg-light text-dark border">{{ pur.total_inverters }}</span></td>
                                    <td class="text-end fw-bold text-dark">{{ pur.total_quantity }}</td>
                                </tr>
                                <tr v-if="purchaseRegisterList.length === 0">
                                    <td colspan="8" class="text-center py-5 text-secondary">
                                        <i class="bi bi-inbox fs-1 d-block mb-2 text-muted"></i>
                                        No purchase records found matching your search.
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>

        <!-- ======================================================== -->
        <!-- PURCHASE REGISTER DETAIL VIEW -->
        <!-- ======================================================== -->
        <div v-if="currentView === 'purchase_register_detail' && selectedPurchaseRegister">
            <div class="topbar">
                <div class="topbar-title">
                    <div class="d-flex align-items-center gap-2">
                        <h3>Purchase Trace</h3>
                        <span class="badge bg-success fs-6">{{ selectedPurchaseRegister.purchase_number }}</span>
                    </div>
                    <p>DO Number: {{ selectedPurchaseRegister.do_number || '-' }} &bull; Date: {{ selectedPurchaseRegister.formatted_date }}</p>
                </div>
                <div>
                    <button class="btn btn-outline-secondary" @click="navigate('purchase_register')"><i class="bi bi-arrow-left me-1"></i> Back to Register</button>
                    <button class="btn btn-outline-dark" onclick="window.print()"><i class="bi bi-printer me-1"></i> Print</button>
                </div>
            </div>

            <!-- Header Info -->
            <div class="app-card mb-4">
                <div class="app-card-header bg-light">
                    <h6 class="m-0 fw-bold text-dark"><i class="bi bi-info-circle me-1 text-primary"></i> Purchase Information</h6>
                </div>
                <div class="app-card-body">
                    <div class="row g-4">
                        <div class="col-md-3">
                            <small class="text-secondary d-block fw-semibold">Supplier</small>
                            <span class="fw-bold fs-6 text-dark">{{ selectedPurchaseRegister.supplier_name }}</span>
                        </div>
                        <div class="col-md-3">
                            <small class="text-secondary d-block fw-semibold">Date</small>
                            <span class="fw-bold fs-6">{{ selectedPurchaseRegister.formatted_date }}</span>
                        </div>
                        <div class="col-md-3">
                            <small class="text-secondary d-block fw-semibold">Invoice Number</small>
                            <span class="fw-medium">{{ selectedPurchaseRegister.invoice_number || '-' }}</span>
                        </div>
                        <div class="col-md-3">
                            <small class="text-secondary d-block fw-semibold">DO Number</small>
                            <span class="fw-bold text-primary">{{ selectedPurchaseRegister.do_number || '-' }}</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Purchase Summary -->
            <div class="app-card mb-4">
                <div class="app-card-header bg-light">
                    <h6 class="m-0 fw-bold text-dark"><i class="bi bi-boxes me-1 text-primary"></i> Inventory Flow Summary</h6>
                </div>
                <div class="app-card-body p-0">
                    <div class="table-responsive">
                        <table class="table table-bordered mb-0 align-middle">
                            <thead class="table-light">
                                <tr>
                                    <th>ITEM</th>
                                    <th class="text-center text-primary">PURCHASED</th>
                                    <th class="text-center text-danger">SOLD / USED</th>
                                    <th class="text-center text-success">AVAILABLE</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="it in selectedPurchaseRegister.summary" :key="it.purchase_item_id">
                                    <td class="fw-semibold">{{ it.item_name }} <span v-if="it.serial_required" class="badge bg-light text-dark border ms-1">Serial Tracked</span></td>
                                    <td class="text-center fw-bold fs-6 text-primary">{{ it.quantity }}</td>
                                    <td class="text-center fw-bold fs-6 text-danger">{{ it.sold_qty }}</td>
                                    <td class="text-center fw-bold fs-6 text-success">{{ it.available_qty }}</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Serial Numbers Details -->
            <div class="app-card mb-4" v-if="selectedPurchaseRegister.serials && selectedPurchaseRegister.serials.length > 0">
                <div class="app-card-header bg-light d-flex justify-content-between align-items-center">
                    <h6 class="m-0 fw-bold text-dark"><i class="bi bi-upc-scan me-1 text-primary"></i> Serial Tracking (DCR Panels & Inverters)</h6>
                </div>
                <div class="app-card-body p-0">
                    <div class="table-responsive">
                        <table class="table table-hover align-middle mb-0 custom-table">
                            <thead class="table-light">
                                <tr>
                                    <th>SERIAL NUMBER</th>
                                    <th>ITEM</th>
                                    <th>STATUS</th>
                                    <th>SOLD TO</th>
                                    <th>SALE NO.</th>
                                    <th>SALE DATE</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="sn in selectedPurchaseRegister.serials" :key="sn.serial_number" class="clickable-row" @click="openSerialHistory(sn)">
                                    <td class="fw-bold font-monospace">{{ sn.serial_number }}</td>
                                    <td>{{ sn.item_name }}</td>
                                    <td>
                                        <span class="badge" :class="sn.status === 'Available' ? 'bg-success' : 'bg-danger'">
                                            {{ sn.status }}
                                        </span>
                                    </td>
                                    <td>{{ sn.sold_to }}</td>
                                    <td>
                                        <span v-if="sn.sale_number" class="badge bg-light text-dark border">{{ sn.sale_number }}</span>
                                        <span v-else>-</span>
                                    </td>
                                    <td>{{ sn.formatted_sale_date }}</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
        """
    
    # insert before <div v-if="currentView === 'serial_search'">
    search_marker = """<!-- ======================================================== -->
        <!-- SERIAL SEARCH VIEW -->"""
    content = content.replace(search_marker, vue_views + '\n        ' + search_marker)


    # 3. Serial History Modal
    modal_html = """
    <!-- Serial History Modal -->
    <div class="modal fade" id="serialHistoryModal" tabindex="-1">
        <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content" v-if="selectedSerialHistory">
                <div class="modal-header border-0 bg-light">
                    <h5 class="modal-title fw-bold">Serial History</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body p-4">
                    <div class="text-center mb-4">
                        <h4 class="font-monospace fw-bold mb-1">{{ selectedSerialHistory.serial_number }}</h4>
                        <div class="text-secondary">{{ selectedSerialHistory.item_name }}</div>
                        <span class="badge mt-2 fs-6" :class="selectedSerialHistory.status === 'Available' ? 'bg-success' : 'bg-danger'">
                            {{ selectedSerialHistory.status }}
                        </span>
                    </div>
                    
                    <h6 class="fw-bold mb-3 text-primary border-bottom pb-2">1. Purchase Record</h6>
                    <div class="row mb-4">
                        <div class="col-6 mb-2"><small class="text-secondary d-block">Purchase No.</small><strong>{{ selectedPurchaseRegister.purchase_number }}</strong></div>
                        <div class="col-6 mb-2"><small class="text-secondary d-block">Purchase Date</small><strong>{{ selectedPurchaseRegister.formatted_date }}</strong></div>
                        <div class="col-6 mb-2"><small class="text-secondary d-block">Supplier</small><strong>{{ selectedPurchaseRegister.supplier_name }}</strong></div>
                        <div class="col-6 mb-2"><small class="text-secondary d-block">DO Number</small><strong class="text-primary">{{ selectedPurchaseRegister.do_number || '-' }}</strong></div>
                    </div>
                    
                    <template v-if="selectedSerialHistory.status === 'Sold'">
                        <h6 class="fw-bold mb-3 text-danger border-bottom pb-2">2. Sale Record</h6>
                        <div class="row">
                            <div class="col-6 mb-2"><small class="text-secondary d-block">Sale No.</small><strong>{{ selectedSerialHistory.sale_number }}</strong></div>
                            <div class="col-6 mb-2"><small class="text-secondary d-block">Sale Date</small><strong>{{ selectedSerialHistory.formatted_sale_date }}</strong></div>
                            <div class="col-12"><small class="text-secondary d-block">Sold To</small><strong>{{ selectedSerialHistory.sold_to }}</strong></div>
                        </div>
                    </template>
                </div>
                <div class="modal-footer border-0">
                    <button type="button" class="btn btn-secondary w-100" data-bs-dismiss="modal">Close</button>
                </div>
            </div>
        </div>
    </div>
    """
    # Insert modal before </main>
    content = content.replace("</main>", modal_html + "\n    </main>")


    # 4. Vue Data State
    data_injection = """
                // Register state
                purchaseRegisterSearch: '',
                purchaseRegisterList: [],
                selectedPurchaseRegister: null,
                selectedSerialHistory: null,"""
    # Find activeItemOptions to inject after
    data_marker = "activeItemOptions() {"
    idx2 = content.rfind("return {", 0, content.find(data_marker))
    if idx2 != -1:
        content = content[:idx2+8] + data_injection + content[idx2+8:]

    # 5. Vue Methods
    methods_injection = """
        // ---------- Purchase Register Operations ----------
        async fetchPurchaseRegister() {
            try {
                const res = await axios.get('/api/purchase_register', { params: { q: this.purchaseRegisterSearch } });
                this.purchaseRegisterList = res.data;
            } catch (err) {
                console.error("Error fetching purchase register:", err);
            }
        },
        async openPurchaseRegisterDetail(id) {
            try {
                const res = await axios.get(`/api/purchase_register/${id}`);
                this.selectedPurchaseRegister = res.data;
                this.navigate('purchase_register_detail');
            } catch (err) {
                alert('Purchase not found or error loading register details.');
            }
        },
        openSerialHistory(serialObj) {
            this.selectedSerialHistory = serialObj;
            new bootstrap.Modal(document.getElementById('serialHistoryModal')).show();
        },
"""
    # find openSerialSearch
    method_marker = "async searchSerial() {"
    content = content.replace(method_marker, methods_injection + method_marker)

    # 6. navigate() method modifications
    nav_injection = """
            } else if (view === 'purchase_register') {
                this.fetchPurchaseRegister();"""
    content = content.replace("} else if (view === 'sales') {", nav_injection + "\n            } else if (view === 'sales') {")


    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend patched successfully.")

if __name__ == '__main__':
    patch_html()
