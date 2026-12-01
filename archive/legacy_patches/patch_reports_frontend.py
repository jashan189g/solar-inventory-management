"""
Frontend patch for Reports functionality.
"""
import os
import re

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Add Sidebar Link
    sidebar_link = """            <a class="nav-link-btn" :class="{active: currentView === 'reports'}" @click.prevent="navigate('reports')">
                <i class="bi bi-bar-chart-line-fill"></i>
                <span>Reports</span>
            </a>
        </nav>"""
    if "navigate('reports')" not in content:
        content = content.replace("</nav>", sidebar_link, 1)

    # 2. Add Reports HTML View
    # We will inject it right before `</main>`
    reports_html = """
        <!-- REPORTS VIEW -->
        <!-- ======================================================== -->
        <div v-if="currentView === 'reports'">
            <div class="topbar d-print-none">
                <div class="d-flex align-items-center gap-3">
                    <h4 class="m-0 fw-bold text-dark">Business Reports</h4>
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-outline-secondary fw-semibold bg-white" @click="printPage()">
                        <i class="bi bi-printer me-1"></i> Print Report
                    </button>
                </div>
            </div>

            <div class="container-fluid px-4 py-4 pb-5">
                
                <!-- Date Filter (Hidden in Print) -->
                <div class="card border-0 shadow-sm mb-4 d-print-none" style="border-radius: 12px;">
                    <div class="card-body p-3">
                        <div class="row g-3 align-items-end">
                            <div class="col-md-3">
                                <label class="form-label fw-semibold text-secondary small">Quick Select</label>
                                <select class="form-select border-secondary-subtle bg-light" v-model="reportFilter.quick" @change="applyQuickFilter(); fetchReports()">
                                    <option value="today">Today</option>
                                    <option value="this_week">This Week</option>
                                    <option value="this_month">This Month</option>
                                    <option value="last_month">Last Month</option>
                                    <option value="this_year">This Year</option>
                                    <option value="custom">Custom Period</option>
                                </select>
                            </div>
                            <div class="col-md-3">
                                <label class="form-label fw-semibold text-secondary small">From Date</label>
                                <input type="date" class="form-control" v-model="reportFilter.from" @change="reportFilter.quick='custom'">
                            </div>
                            <div class="col-md-3">
                                <label class="form-label fw-semibold text-secondary small">To Date</label>
                                <input type="date" class="form-control" v-model="reportFilter.to" @change="reportFilter.quick='custom'">
                            </div>
                            <div class="col-md-3 d-flex gap-2">
                                <button class="btn btn-primary fw-semibold flex-grow-1" @click="fetchReports()">
                                    <i class="bi bi-funnel-fill me-1"></i> Apply Filter
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <div v-if="reportsLoading" class="text-center py-5 d-print-none">
                    <div class="spinner-border text-primary" role="status"></div>
                    <div class="mt-2 text-secondary fw-semibold">Generating Reports...</div>
                </div>

                <div v-else-if="reports" id="reportPrintArea">
                    
                    <!-- Print Header -->
                    <div class="d-none d-print-block text-center mb-4 print-only-header">
                        <h2 class="fw-bold mb-1">Sales & Purchase Report</h2>
                        <p class="text-muted fs-5">Period: {{ formatDateDisplay(reportFilter.from) }} to {{ formatDateDisplay(reportFilter.to) }}</p>
                    </div>

                    <!-- Row 1: Summary Cards -->
                    <div class="row g-4 mb-4">
                        <div class="col-md-6">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px; border-top: 4px solid #0d6efd !important;">
                                <div class="card-header bg-white border-0 pt-4 pb-0">
                                    <h5 class="fw-bold text-dark mb-0"><i class="bi bi-graph-up-arrow text-primary me-2"></i>Sales Summary</h5>
                                </div>
                                <div class="card-body">
                                    <div class="row text-center mb-3">
                                        <div class="col-4">
                                            <h3 class="fw-bold text-primary mb-0">{{ reports.sales_summary.total_sales }}</h3>
                                            <small class="text-muted fw-semibold">Total Sales</small>
                                        </div>
                                        <div class="col-4 border-start border-end">
                                            <h4 class="fw-bold text-dark mb-0">{{ reports.sales_summary.customer_sales }}</h4>
                                            <small class="text-muted fw-semibold">Customer</small>
                                        </div>
                                        <div class="col-4">
                                            <h4 class="fw-bold text-dark mb-0">{{ reports.sales_summary.dealer_sales }}</h4>
                                            <small class="text-muted fw-semibold">Dealer</small>
                                        </div>
                                    </div>
                                    <ul class="list-group list-group-flush border-top pt-2">
                                        <li class="list-group-item d-flex justify-content-between align-items-center border-0 px-0 py-2">
                                            <span class="text-secondary fw-semibold">Total Panels Sold</span>
                                            <span class="badge bg-primary rounded-pill fs-6">{{ reports.sales_summary.total_panels_sold }}</span>
                                        </li>
                                        <li class="list-group-item d-flex justify-content-between align-items-center border-0 px-0 py-2">
                                            <span class="text-secondary fw-semibold">Total Inverters Sold</span>
                                            <span class="badge bg-primary rounded-pill fs-6">{{ reports.sales_summary.total_inverters_sold }}</span>
                                        </li>
                                        <li class="list-group-item d-flex justify-content-between align-items-center border-0 px-0 py-2">
                                            <span class="text-secondary fw-semibold">Total Kits Sold</span>
                                            <span class="badge bg-success rounded-pill fs-6">{{ reports.sales_summary.total_kits_sold }}</span>
                                        </li>
                                    </ul>
                                </div>
                            </div>
                        </div>

                        <div class="col-md-6">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px; border-top: 4px solid #198754 !important;">
                                <div class="card-header bg-white border-0 pt-4 pb-0">
                                    <h5 class="fw-bold text-dark mb-0"><i class="bi bi-cart-check text-success me-2"></i>Purchase Summary</h5>
                                </div>
                                <div class="card-body">
                                    <div class="row text-center mb-3">
                                        <div class="col-12">
                                            <h3 class="fw-bold text-success mb-0">{{ reports.purchases_summary.total_purchases }}</h3>
                                            <small class="text-muted fw-semibold">Total Purchase Entries</small>
                                        </div>
                                    </div>
                                    <ul class="list-group list-group-flush border-top pt-2">
                                        <li class="list-group-item d-flex justify-content-between align-items-center border-0 px-0 py-2">
                                            <span class="text-secondary fw-semibold">Total Panels Purchased</span>
                                            <span class="badge bg-success rounded-pill fs-6">{{ reports.purchases_summary.total_panels_purchased }}</span>
                                        </li>
                                        <li class="list-group-item d-flex justify-content-between align-items-center border-0 px-0 py-2">
                                            <span class="text-secondary fw-semibold">Total Inverters Purchased</span>
                                            <span class="badge bg-success rounded-pill fs-6">{{ reports.purchases_summary.total_inverters_purchased }}</span>
                                        </li>
                                        <li class="list-group-item d-flex justify-content-between align-items-center border-0 px-0 py-2">
                                            <span class="text-secondary fw-semibold">Total Quantity Purchased</span>
                                            <span class="badge bg-dark rounded-pill fs-6">{{ reports.purchases_summary.total_quantity }}</span>
                                        </li>
                                    </ul>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Row 2: Monthly Summary & Kits -->
                    <div class="row g-4 mb-4">
                        <div class="col-md-8">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Period Summary</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Category</th>
                                                    <th class="text-center">Purchased</th>
                                                    <th class="text-center">Sold</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr>
                                                    <td class="ps-4 fw-semibold">Panels</td>
                                                    <td class="text-center fw-bold">{{ reports.purchases_summary.total_panels_purchased }}</td>
                                                    <td class="text-center fw-bold">{{ reports.sales_summary.total_panels_sold }}</td>
                                                </tr>
                                                <tr>
                                                    <td class="ps-4 fw-semibold">Inverters</td>
                                                    <td class="text-center fw-bold">{{ reports.purchases_summary.total_inverters_purchased }}</td>
                                                    <td class="text-center fw-bold">{{ reports.sales_summary.total_inverters_sold }}</td>
                                                </tr>
                                                <tr>
                                                    <td class="ps-4 fw-semibold">Kits (Derived from Inverters)</td>
                                                    <td class="text-center text-muted">—</td>
                                                    <td class="text-center fw-bold text-success">{{ reports.sales_summary.total_kits_sold }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Kits Sold</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Kit Capacity</th>
                                                    <th class="text-center">Kits Sold</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.kit_sales.length === 0">
                                                    <td colspan="2" class="text-center text-muted py-3">No kits sold in period</td>
                                                </tr>
                                                <tr v-for="k in reports.kit_sales">
                                                    <td class="ps-4 fw-semibold">{{ k.watt_capacity }}</td>
                                                    <td class="text-center fw-bold text-success">{{ k.kits_sold }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Row 3: Sales & Purchase Breakdown -->
                    <div class="row g-4 mb-4">
                        <div class="col-md-6">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Sales Breakdown</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Item</th>
                                                    <th>Capacity</th>
                                                    <th>DCR</th>
                                                    <th class="text-end pe-4">Qty Sold</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.sales_breakdown.length === 0">
                                                    <td colspan="4" class="text-center text-muted py-4">No sales in period</td>
                                                </tr>
                                                <tr v-for="i in reports.sales_breakdown">
                                                    <td class="ps-4 fw-semibold">{{ i.item_name }}</td>
                                                    <td>{{ i.watt_capacity || '—' }}</td>
                                                    <td>{{ i.dcr || '—' }}</td>
                                                    <td class="text-end pe-4 fw-bold">{{ i.qty_sold }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Purchase Breakdown</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Item</th>
                                                    <th>Capacity</th>
                                                    <th>DCR</th>
                                                    <th class="text-end pe-4">Qty Purchased</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.purchases_breakdown.length === 0">
                                                    <td colspan="4" class="text-center text-muted py-4">No purchases in period</td>
                                                </tr>
                                                <tr v-for="i in reports.purchases_breakdown">
                                                    <td class="ps-4 fw-semibold">{{ i.item_name }}</td>
                                                    <td>{{ i.watt_capacity || '—' }}</td>
                                                    <td>{{ i.dcr || '—' }}</td>
                                                    <td class="text-end pe-4 fw-bold">{{ i.qty_purchased }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Row 4: Panel & Inverter Reports -->
                    <div class="row g-4 mb-4">
                        <div class="col-md-6">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Panel Report</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Panel Type</th>
                                                    <th>Watt</th>
                                                    <th class="text-center">Purchased</th>
                                                    <th class="text-center">Sold</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.panel_report.length === 0">
                                                    <td colspan="4" class="text-center text-muted py-4">No panels found</td>
                                                </tr>
                                                <tr v-for="p in reports.panel_report">
                                                    <td class="ps-4 fw-semibold">{{ p.dcr === 'Yes' ? 'DCR' : 'Non-DCR' }}</td>
                                                    <td>{{ p.watt_capacity }}</td>
                                                    <td class="text-center fw-bold">{{ p.purchased }}</td>
                                                    <td class="text-center fw-bold">{{ p.sold }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6">
                            <div class="card border-0 shadow-sm h-100" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Inverter Report</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Capacity</th>
                                                    <th class="text-center">Purchased</th>
                                                    <th class="text-center">Sold</th>
                                                    <th class="text-end pe-4">Available Now</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.inverter_report.length === 0">
                                                    <td colspan="4" class="text-center text-muted py-4">No inverters found</td>
                                                </tr>
                                                <tr v-for="i in reports.inverter_report">
                                                    <td class="ps-4 fw-semibold">{{ i.watt_capacity }}</td>
                                                    <td class="text-center fw-bold">{{ i.purchased }}</td>
                                                    <td class="text-center fw-bold">{{ i.sold }}</td>
                                                    <td class="text-end pe-4 fw-bold text-primary">{{ i.available_now }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Row 5: Party Breakdown -->
                    <div class="row g-4 mb-4">
                        <div class="col-md-12">
                            <div class="card border-0 shadow-sm" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom">
                                    <h5 class="fw-bold text-dark mb-0">Sales by Party</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4">Party</th>
                                                    <th>Sale Type</th>
                                                    <th class="text-center">Panels</th>
                                                    <th class="text-center">Inverters</th>
                                                    <th class="text-center">Kits</th>
                                                    <th class="text-end pe-4">Total Items</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.sales_by_party.length === 0">
                                                    <td colspan="6" class="text-center text-muted py-4">No party sales in period</td>
                                                </tr>
                                                <tr v-for="sp in reports.sales_by_party">
                                                    <td class="ps-4 fw-semibold">{{ sp.party_name }}</td>
                                                    <td><span class="badge bg-light text-dark border">{{ sp.sale_type }}</span></td>
                                                    <td class="text-center">{{ sp.panels }}</td>
                                                    <td class="text-center">{{ sp.inverters }}</td>
                                                    <td class="text-center text-success">{{ sp.kits }}</td>
                                                    <td class="text-end pe-4 fw-bold">{{ sp.total }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Row 6: Trend / Monthly View -->
                    <div class="row g-4 mb-4">
                        <div class="col-md-12">
                            <div class="card border-0 shadow-sm" style="border-radius: 12px;">
                                <div class="card-header bg-white border-0 pt-4 pb-3 border-bottom d-flex justify-content-between align-items-center">
                                    <h5 class="fw-bold text-dark mb-0">Monthly Trend View</h5>
                                </div>
                                <div class="card-body p-0">
                                    <div class="table-responsive">
                                        <table class="table table-hover align-middle mb-0">
                                            <thead class="table-light text-secondary">
                                                <tr>
                                                    <th class="ps-4 border-end">Month</th>
                                                    <th class="text-center text-success" colspan="3">Sold</th>
                                                    <th class="text-center border-start text-primary" colspan="2">Purchased</th>
                                                </tr>
                                                <tr>
                                                    <th class="ps-4 border-end border-bottom-0"></th>
                                                    <th class="text-center">Panels</th>
                                                    <th class="text-center">Inverters</th>
                                                    <th class="text-center">Kits</th>
                                                    <th class="text-center border-start">Panels</th>
                                                    <th class="text-center">Inverters</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr v-if="reports.trend_data.length === 0">
                                                    <td colspan="6" class="text-center text-muted py-4">No activity in period</td>
                                                </tr>
                                                <tr v-for="t in reports.trend_data">
                                                    <td class="ps-4 fw-bold border-end">{{ formatMonthDisplay(t.month) }}</td>
                                                    <td class="text-center">{{ t.panels_sold }}</td>
                                                    <td class="text-center">{{ t.inverters_sold }}</td>
                                                    <td class="text-center text-success">{{ t.kits_sold }}</td>
                                                    <td class="text-center border-start">{{ t.panels_purchased }}</td>
                                                    <td class="text-center">{{ t.inverters_purchased }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                </div>
            </div>
        </div>
"""
    if "<!-- REPORTS VIEW -->" not in content:
        content = content.replace("</main>", reports_html + "\n    </main>")
    
    # 3. Inject Vue State variables
    state_injection = """
            reports: null,
            reportsLoading: false,
            reportFilter: {
                from: '',
                to: '',
                quick: 'this_month'
            },
"""
    if "reportFilter:" not in content:
        content = content.replace("saleSearchTerm: '',", "saleSearchTerm: '',\n" + state_injection)
    
    # 4. Add methods
    methods_injection = """
        formatDateDisplay(dateStr) {
            if (!dateStr) return '';
            const parts = dateStr.split('-');
            if (parts.length === 3) return `${parts[2]}-${parts[1]}-${parts[0]}`;
            return dateStr;
        },
        formatMonthDisplay(monthStr) {
            if (!monthStr) return '';
            const [y, m] = monthStr.split('-');
            const date = new Date(y, parseInt(m)-1, 1);
            return date.toLocaleString('default', { month: 'long', year: 'numeric' });
        },
        applyQuickFilter() {
            const today = new Date();
            const y = today.getFullYear();
            const m = today.getMonth();
            const d = today.getDate();
            
            const formatDate = (date) => {
                const dd = String(date.getDate()).padStart(2, '0');
                const mm = String(date.getMonth() + 1).padStart(2, '0');
                const yyyy = date.getFullYear();
                return `${yyyy}-${mm}-${dd}`;
            };

            if (this.reportFilter.quick === 'today') {
                this.reportFilter.from = formatDate(today);
                this.reportFilter.to = formatDate(today);
            } else if (this.reportFilter.quick === 'this_week') {
                const firstDay = new Date(today.setDate(today.getDate() - today.getDay()));
                const lastDay = new Date(today.setDate(today.getDate() - today.getDay() + 6));
                this.reportFilter.from = formatDate(firstDay);
                this.reportFilter.to = formatDate(lastDay);
            } else if (this.reportFilter.quick === 'this_month') {
                const firstDay = new Date(y, m, 1);
                const lastDay = new Date(y, m + 1, 0);
                this.reportFilter.from = formatDate(firstDay);
                this.reportFilter.to = formatDate(lastDay);
            } else if (this.reportFilter.quick === 'last_month') {
                const firstDay = new Date(y, m - 1, 1);
                const lastDay = new Date(y, m, 0);
                this.reportFilter.from = formatDate(firstDay);
                this.reportFilter.to = formatDate(lastDay);
            } else if (this.reportFilter.quick === 'this_year') {
                const firstDay = new Date(y, 0, 1);
                const lastDay = new Date(y, 11, 31);
                this.reportFilter.from = formatDate(firstDay);
                this.reportFilter.to = formatDate(lastDay);
            }
        },
        async fetchReports() {
            this.reportsLoading = true;
            try {
                const params = new URLSearchParams();
                if (this.reportFilter.from) params.append('from', this.reportFilter.from);
                if (this.reportFilter.to) params.append('to', this.reportFilter.to);
                const res = await axios.get('/api/reports?' + params.toString());
                this.reports = res.data;
            } catch (err) {
                console.error(err);
                this.showToast('Failed to load reports', 'error');
            } finally {
                this.reportsLoading = false;
            }
        },
"""
    if "fetchReports()" not in content:
        content = content.replace("fetchDashboardStats() {", methods_injection + "\n        fetchDashboardStats() {")

    # 5. Add navigate block
    navigate_block = """            } else if (view === 'reports') {
                if (!this.reportFilter.from) {
                    this.applyQuickFilter();
                }
                this.fetchReports();"""
    
    if "view === 'reports'" not in content:
        content = content.replace("} else if (view === 'new_sale') {", navigate_block + "\n            } else if (view === 'new_sale') {")

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend reports patch applied successfully.")

if __name__ == '__main__':
    patch()
