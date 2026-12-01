import os, re

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    new_html = """        <!-- REPORTS VIEW -->
        <!-- ======================================================== -->
        <div v-if="currentView === 'reports'" class="d-flex flex-column h-100 pb-5">
            <div class="topbar d-print-none">
                <div class="d-flex align-items-center gap-3">
                    <h4 class="m-0 fw-bold text-dark">Reports</h4>
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-outline-success fw-semibold bg-white" @click="exportReportsToExcel()">
                        <i class="bi bi-file-earmark-excel me-1"></i> Export Excel
                    </button>
                    <button class="btn btn-outline-secondary fw-semibold bg-white" @click="printPage()">
                        <i class="bi bi-printer me-1"></i> Print Report
                    </button>
                </div>
            </div>

            <div class="container-fluid px-4 py-4 flex-grow-1">
                
                <!-- Filters -->
                <div class="card border-0 shadow-sm mb-4 d-print-none" style="border-radius: 12px;">
                    <div class="card-body p-3">
                        <div class="row g-3 align-items-end">
                            <div class="col-md-2">
                                <label class="form-label fw-semibold text-secondary small">From Date</label>
                                <input type="date" class="form-control" v-model="reportFilter.from">
                            </div>
                            <div class="col-md-2">
                                <label class="form-label fw-semibold text-secondary small">To Date</label>
                                <input type="date" class="form-control" v-model="reportFilter.to">
                            </div>
                            <div class="col-md-3">
                                <label class="form-label fw-semibold text-secondary small">Party</label>
                                <select class="form-select" v-model="reportFilter.party_id">
                                    <option value="ALL">All Parties</option>
                                    <option v-for="p in parties" :key="p.id" :value="p.id">{{ p.party_name }}</option>
                                </select>
                            </div>
                            <div class="col-md-2">
                                <label class="form-label fw-semibold text-secondary small">Type</label>
                                <select class="form-select" v-model="reportFilter.type">
                                    <option value="ALL">All</option>
                                    <option value="PURCHASE">Purchase</option>
                                    <option value="SALE">Sale</option>
                                </select>
                            </div>
                            <div class="col-md-3 d-flex gap-2">
                                <button class="btn btn-primary fw-semibold flex-grow-1" @click="fetchReports()">
                                    Apply Filter
                                </button>
                                <button class="btn btn-light fw-semibold border" @click="resetReportFilter()">
                                    Reset
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <div v-if="reportsLoading" class="text-center py-5 d-print-none">
                    <div class="spinner-border text-primary" role="status"></div>
                </div>

                <div v-else-if="reports && reports.ledger" id="reportPrintArea">
                    
                    <div class="d-none d-print-block text-center mb-4 print-only-header">
                        <h2 class="fw-bold mb-1">Transaction Report</h2>
                        <p class="text-muted fs-5">Period: {{ formatDateDisplay(reportFilter.from) }} to {{ formatDateDisplay(reportFilter.to) }}</p>
                    </div>

                    <div class="card border-0 shadow-sm" style="border-radius: 12px;">
                        <div class="card-body p-0">
                            <div class="table-responsive">
                                <table class="table table-hover align-middle mb-0">
                                    <thead class="table-light text-secondary">
                                        <tr>
                                            <th class="ps-4">Date</th>
                                            <th>Type</th>
                                            <th>Party</th>
                                            <th>Party Type</th>
                                            <th>Item</th>
                                            <th class="text-end">Qty</th>
                                            <th class="text-end pe-4 d-print-none">Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <tr v-if="reports.ledger.length === 0">
                                            <td colspan="7" class="text-center text-muted py-5">No transactions found for selected filters</td>
                                        </tr>
                                        <tr v-for="(row, idx) in reports.ledger" :key="idx" class="clickable-row" @click="openTransactionFromReport(row)">
                                            <td class="ps-4">{{ formatDateDisplay(row.date) }}</td>
                                            <td>
                                                <span class="badge" :class="row.type === 'PURCHASE' ? 'bg-primary' : 'bg-success'">{{ row.type }}</span>
                                            </td>
                                            <td class="fw-semibold">{{ row.party_name }}</td>
                                            <td><span class="badge bg-light text-dark border">{{ row.party_type }}</span></td>
                                            <td>{{ row.item }}</td>
                                            <td class="text-end fw-bold">{{ row.qty }}</td>
                                            <td class="text-end pe-4 d-print-none">
                                                <button v-if="row.item_type_group === 'Panel'" class="btn btn-sm btn-outline-secondary" @click.stop="openSerialsForReportLine(row)">
                                                    View Serials
                                                </button>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>

                    <div class="mt-4 row g-3 text-center d-print-none">
                        <div class="col-md-4">
                            <div class="p-3 bg-white shadow-sm rounded-3 border">
                                <h6 class="text-muted mb-1">Total Transactions</h6>
                                <h4 class="mb-0 fw-bold">{{ reports.summary.total_transactions }}</h4>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="p-3 bg-white shadow-sm rounded-3 border">
                                <h6 class="text-muted mb-1">Total Panels</h6>
                                <h4 class="mb-0 fw-bold">{{ reports.summary.total_panels }}</h4>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="p-3 bg-white shadow-sm rounded-3 border">
                                <h6 class="text-muted mb-1">Total Inverters</h6>
                                <h4 class="mb-0 fw-bold">{{ reports.summary.total_inverters }}</h4>
                            </div>
                        </div>
                    </div>
                    
                    <div class="d-none d-print-block mt-4 pt-3 border-top">
                        <div class="row">
                            <div class="col-4"><strong>Total Transactions:</strong> {{ reports.summary.total_transactions }}</div>
                            <div class="col-4"><strong>Total Panels:</strong> {{ reports.summary.total_panels }}</div>
                            <div class="col-4"><strong>Total Inverters:</strong> {{ reports.summary.total_inverters }}</div>
                        </div>
                    </div>

                </div>
            </div>
        </div>
    </main>"""

    new_content = re.sub(r'<!-- REPORTS VIEW -->.*?</main>', new_html, content, flags=re.DOTALL)

    # State injection (update reportFilter)
    state_injection = """
            reportFilter: {
                from: '',
                to: '',
                party_id: 'ALL',
                type: 'ALL',
                quick: 'this_month'
            },
"""
    new_content = re.sub(r'reportFilter:\s*\{.*?\},', state_injection.strip() + ',', new_content, flags=re.DOTALL)
    
    # Method additions
    methods_injection = """
        resetReportFilter() {
            this.reportFilter.party_id = 'ALL';
            this.reportFilter.type = 'ALL';
            this.applyQuickFilter();
            this.fetchReports();
        },
        exportReportsToExcel() {
            if (!this.reports || !this.reports.ledger) return;
            let csv = 'Date,Type,Party,Party Type,Item,Qty\\n';
            this.reports.ledger.forEach(r => {
                csv += `${this.formatDateDisplay(r.date)},${r.type},"${r.party_name}","${r.party_type}","${r.item}",${r.qty}\\n`;
            });
            const blob = new Blob([csv], { type: 'text/csv' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.setAttribute('href', url);
            a.setAttribute('download', 'Reports_Export.csv');
            a.click();
        },
        openTransactionFromReport(row) {
            if (row.type === 'PURCHASE') {
                this.openPurchaseDetail(row.trans_id);
            } else {
                this.openSaleDetail(row.trans_id);
            }
        },
        async openSerialsForReportLine(row) {
            try {
                const res = await axios.get(`/api/reports/serials?type=${row.type}&line_id=${row.line_id}`);
                this.serialsModal.title = `Serials for ${row.item} (Qty: ${row.qty})`;
                this.serialsModal.list = res.data;
                this.serialsModal.search = '';
                this.serialsModal.show = true;
                this.$nextTick(() => {
                    const el = document.getElementById('serialsModal');
                    if(el) {
                        if (!this.bsSerialsModal) this.bsSerialsModal = new bootstrap.Modal(el);
                        this.bsSerialsModal.show();
                    }
                });
            } catch(e) {
                console.error(e);
                this.showToast('Failed to load serials', 'error');
            }
        },
        async fetchReports() {
            this.reportsLoading = true;
            try {
                const params = new URLSearchParams();
                if (this.reportFilter.from) params.append('from', this.reportFilter.from);
                if (this.reportFilter.to) params.append('to', this.reportFilter.to);
                if (this.reportFilter.party_id) params.append('party_id', this.reportFilter.party_id);
                if (this.reportFilter.type) params.append('type', this.reportFilter.type);
                const res = await axios.get('/api/reports?' + params.toString());
                this.reports = res.data;
            } catch (err) {
                console.error(err);
                this.showToast('Failed to load reports', 'error');
            } finally {
                this.reportsLoading = false;
            }
        },"""
    new_content = re.sub(r'async fetchReports\(\)\s*\{.*?\},', methods_injection.strip() + ',', new_content, flags=re.DOTALL)
    
    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Frontend patched successfully")

if __name__ == '__main__':
    patch()
