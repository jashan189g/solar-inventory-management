"""
Patch index.html to replace the simple login screen with a professional
Company Management dashboard.
"""
import re

def patch():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # ============================================================
    # 1. Replace the LOGIN VIEW with full Company Management page
    # ============================================================
    old_login_start = '<!-- LOGIN / SELECT COMPANY VIEW -->'
    old_login_end_marker = '<!-- 1. DASHBOARD VIEW -->'
    
    start_idx = content.find(old_login_start)
    end_idx = content.find(old_login_end_marker)
    
    if start_idx == -1 or end_idx == -1:
        print("ERROR: Could not find login view markers!")
        return
    
    # Go back to find the <!-- === line before LOGIN
    pre_start = content.rfind('<!-- ===', 0, start_idx)
    
    new_login_view = '''<!-- ======================================================== -->
        <!-- COMPANY MANAGEMENT VIEW -->
        <!-- ======================================================== -->
        <div v-if="currentView === 'login'" style="min-height: 100vh; background: linear-gradient(135deg, #f5f7fa 0%, #e4e9f0 100%);">
            
            <!-- Header Bar -->
            <div class="bg-white border-bottom shadow-sm px-4 py-3">
                <div class="d-flex justify-content-between align-items-center" style="max-width: 1200px; margin: 0 auto;">
                    <div class="d-flex align-items-center gap-3">
                        <div class="bg-primary bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center" style="width: 48px; height: 48px;">
                            <i class="bi bi-sun-fill text-primary fs-4"></i>
                        </div>
                        <div>
                            <h4 class="fw-bold mb-0 text-dark">Solar Inventory</h4>
                            <small class="text-secondary">Select a company to continue</small>
                        </div>
                    </div>
                    <div class="d-flex gap-2">
                        <button class="btn btn-outline-success" @click="$refs.companyRestoreInput.click()">
                            <i class="bi bi-cloud-arrow-up me-1"></i> Restore Data
                        </button>
                        <input type="file" ref="companyRestoreInput" style="display: none" accept=".db" @change="handleCompanyRestore">
                        <button class="btn btn-primary" @click="showAddCompanyModal()">
                            <i class="bi bi-plus-lg me-1"></i> Add New Company
                        </button>
                    </div>
                </div>
            </div>

            <div style="max-width: 1200px; margin: 0 auto; padding: 30px 20px;">
                
                <!-- Search & Sort -->
                <div class="d-flex justify-content-between align-items-center mb-4" v-if="companyList.length > 0">
                    <div class="d-flex align-items-center gap-2">
                        <div class="input-group" style="width: 320px;">
                            <span class="input-group-text bg-white"><i class="bi bi-search text-secondary"></i></span>
                            <input type="text" class="form-control" placeholder="Search companies..." v-model="companySearch">
                        </div>
                    </div>
                    <div class="text-secondary fw-semibold">
                        <i class="bi bi-building me-1"></i> {{ filteredCompanies.length }} {{ filteredCompanies.length === 1 ? 'Company' : 'Companies' }}
                    </div>
                </div>

                <!-- Company Cards -->
                <div class="row g-4" v-if="filteredCompanies.length > 0">
                    <div class="col-md-6 col-lg-4" v-for="comp in filteredCompanies" :key="comp.id">
                        <div class="card border-0 shadow-sm h-100 company-card" :class="{'border-primary border-2': comp.is_active}" style="border-radius: 12px; cursor: pointer; transition: all 0.2s;" @click="openCompanyDirect(comp.id)">
                            <div class="card-body p-4">
                                <div class="d-flex justify-content-between align-items-start mb-3">
                                    <div class="d-flex align-items-center gap-3">
                                        <div class="bg-primary bg-opacity-10 rounded-3 d-flex align-items-center justify-content-center" style="width: 50px; height: 50px;">
                                            <i class="bi bi-building text-primary fs-4"></i>
                                        </div>
                                        <div>
                                            <h6 class="fw-bold mb-0 text-dark">{{ comp.name }}</h6>
                                            <small class="text-secondary" v-if="comp.code">{{ comp.code }}</small>
                                        </div>
                                    </div>
                                    <div class="dropdown" @click.stop>
                                        <button class="btn btn-sm btn-light rounded-circle" data-bs-toggle="dropdown" style="width: 32px; height: 32px; padding: 0;">
                                            <i class="bi bi-three-dots-vertical"></i>
                                        </button>
                                        <ul class="dropdown-menu dropdown-menu-end shadow-sm">
                                            <li><a class="dropdown-item" href="#" @click.prevent="openCompanyDirect(comp.id)"><i class="bi bi-box-arrow-in-right me-2 text-primary"></i> Open Company</a></li>
                                            <li><a class="dropdown-item" href="#" @click.prevent="showEditCompanyModal(comp)"><i class="bi bi-pencil me-2 text-secondary"></i> Edit Company</a></li>
                                            <li><a class="dropdown-item" href="#" @click.prevent="backupCompany(comp.id)"><i class="bi bi-cloud-arrow-down me-2 text-success"></i> Backup Company</a></li>
                                            <li><hr class="dropdown-divider"></li>
                                            <li><a class="dropdown-item text-danger" href="#" @click.prevent="showDeleteCompanyModal(comp)"><i class="bi bi-trash me-2"></i> Delete Company</a></li>
                                        </ul>
                                    </div>
                                </div>
                                
                                <div class="d-flex gap-2 mb-3" v-if="comp.gstin || comp.contact">
                                    <span class="badge bg-light text-dark border" v-if="comp.gstin"><i class="bi bi-receipt me-1"></i>{{ comp.gstin }}</span>
                                    <span class="badge bg-light text-dark border" v-if="comp.contact"><i class="bi bi-telephone me-1"></i>{{ comp.contact }}</span>
                                </div>

                                <div class="row g-2 mb-3">
                                    <div class="col-4 text-center">
                                        <div class="bg-primary bg-opacity-10 rounded-3 py-2">
                                            <div class="fw-bold text-primary fs-6">{{ comp.stats.purchases }}</div>
                                            <small class="text-secondary" style="font-size: 11px;">Purchases</small>
                                        </div>
                                    </div>
                                    <div class="col-4 text-center">
                                        <div class="bg-success bg-opacity-10 rounded-3 py-2">
                                            <div class="fw-bold text-success fs-6">{{ comp.stats.sales }}</div>
                                            <small class="text-secondary" style="font-size: 11px;">Sales</small>
                                        </div>
                                    </div>
                                    <div class="col-4 text-center">
                                        <div class="bg-info bg-opacity-10 rounded-3 py-2">
                                            <div class="fw-bold text-info fs-6">{{ comp.stats.inventory }}</div>
                                            <small class="text-secondary" style="font-size: 11px;">Panels</small>
                                        </div>
                                    </div>
                                </div>

                                <div class="d-flex justify-content-between align-items-center">
                                    <small class="text-secondary"><i class="bi bi-clock me-1"></i>{{ comp.last_opened ? formatDateTime(comp.last_opened) : 'Never opened' }}</small>
                                    <span class="badge bg-success bg-opacity-10 text-success border border-success-subtle" v-if="comp.is_active"><i class="bi bi-check-circle me-1"></i>Active</span>
                                </div>
                            </div>
                            <div class="card-footer bg-transparent border-top-0 p-4 pt-0">
                                <button class="btn btn-primary w-100 py-2 fw-semibold" @click.stop="openCompanyDirect(comp.id)">
                                    <i class="bi bi-box-arrow-in-right me-1"></i> Open Company
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Empty State -->
                <div v-else-if="companyList.length === 0" class="text-center py-5">
                    <div class="card border-0 shadow-sm mx-auto" style="max-width: 500px; border-radius: 16px;">
                        <div class="card-body p-5">
                            <div class="bg-primary bg-opacity-10 rounded-circle d-inline-flex align-items-center justify-content-center mb-4" style="width: 80px; height: 80px;">
                                <i class="bi bi-building-add text-primary" style="font-size: 2.5rem;"></i>
                            </div>
                            <h4 class="fw-bold text-dark mb-2">No companies created yet</h4>
                            <p class="text-secondary mb-4">Create your first company to start managing solar inventory.</p>
                            <button class="btn btn-primary btn-lg px-5 fw-semibold" @click="showAddCompanyModal()">
                                <i class="bi bi-plus-lg me-2"></i> Add New Company
                            </button>
                            <div class="mt-3">
                                <button class="btn btn-link text-success" @click="$refs.companyRestoreInput.click()">
                                    <i class="bi bi-cloud-arrow-up me-1"></i> Or restore from backup
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- No search results -->
                <div v-else class="text-center py-5">
                    <i class="bi bi-search fs-1 text-muted d-block mb-2"></i>
                    <p class="text-secondary">No companies match your search.</p>
                </div>
            </div>
        </div>

        <!-- Add/Edit Company Modal -->
        <div class="modal fade" id="companyFormModal" tabindex="-1">
            <div class="modal-dialog modal-dialog-centered">
                <div class="modal-content border-0 shadow">
                    <div class="modal-header bg-light border-0">
                        <h5 class="modal-title fw-bold">{{ companyForm.id ? 'Edit Company' : 'Add New Company' }}</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body p-4">
                        <div class="mb-3">
                            <label class="form-label fw-semibold">Company Name <span class="text-danger">*</span></label>
                            <input type="text" class="form-control" v-model="companyForm.name" placeholder="e.g. ABC Solar Solutions">
                        </div>
                        <div class="row g-3 mb-3">
                            <div class="col-6">
                                <label class="form-label fw-semibold">Company Code</label>
                                <input type="text" class="form-control" v-model="companyForm.code" placeholder="Optional">
                            </div>
                            <div class="col-6">
                                <label class="form-label fw-semibold">GSTIN</label>
                                <input type="text" class="form-control" v-model="companyForm.gstin" placeholder="GST Number">
                            </div>
                        </div>
                        <div class="row g-3 mb-3">
                            <div class="col-6">
                                <label class="form-label fw-semibold">Contact Number</label>
                                <input type="text" class="form-control" v-model="companyForm.contact" placeholder="Phone">
                            </div>
                            <div class="col-6">
                                <label class="form-label fw-semibold">Email</label>
                                <input type="email" class="form-control" v-model="companyForm.email" placeholder="Email">
                            </div>
                        </div>
                        <div class="mb-3">
                            <label class="form-label fw-semibold">Address</label>
                            <textarea class="form-control" rows="2" v-model="companyForm.address" placeholder="Company address"></textarea>
                        </div>
                    </div>
                    <div class="modal-footer border-0">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                        <button type="button" class="btn btn-primary fw-semibold" @click="saveCompany()">
                            <i class="bi bi-check-lg me-1"></i> {{ companyForm.id ? 'Update Company' : 'Create Company' }}
                        </button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Delete Company Modal -->
        <div class="modal fade" id="deleteCompanyModal" tabindex="-1">
            <div class="modal-dialog modal-dialog-centered">
                <div class="modal-content border-0 shadow">
                    <div class="modal-header bg-danger bg-opacity-10 border-0">
                        <h5 class="modal-title fw-bold text-danger"><i class="bi bi-exclamation-triangle me-2"></i>Delete Company?</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body p-4">
                        <div class="alert alert-danger bg-danger bg-opacity-10 border-danger">
                            <strong>Warning:</strong> All purchases, sales, inventory, serial numbers and company records associated with <strong>{{ deleteCompanyTarget?.name }}</strong> will be permanently deleted.
                        </div>
                        <p class="fw-semibold">To confirm, type the company name below:</p>
                        <input type="text" class="form-control" v-model="deleteConfirmName" :placeholder="deleteCompanyTarget?.name">
                    </div>
                    <div class="modal-footer border-0">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                        <button type="button" class="btn btn-danger fw-semibold" @click="confirmDeleteCompany()" :disabled="deleteConfirmName.toLowerCase() !== (deleteCompanyTarget?.name || '').toLowerCase()">
                            <i class="bi bi-trash me-1"></i> Delete Company
                        </button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Restore Company Modal -->
        <div class="modal fade" id="restoreCompanyModal" tabindex="-1">
            <div class="modal-dialog modal-dialog-centered">
                <div class="modal-content border-0 shadow">
                    <div class="modal-header bg-success bg-opacity-10 border-0">
                        <h5 class="modal-title fw-bold text-success"><i class="bi bi-cloud-arrow-up me-2"></i>Restore Data</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body p-4">
                        <div class="mb-3">
                            <label class="form-label fw-semibold">Company Name for Restored Data <span class="text-danger">*</span></label>
                            <input type="text" class="form-control" v-model="restoreCompanyName" placeholder="Enter company name">
                        </div>
                        <div class="mb-3">
                            <label class="form-label fw-semibold">Restore Mode</label>
                            <select class="form-select" v-model="restoreMode">
                                <option value="new">Restore as New Company</option>
                                <option value="replace">Replace Existing Company</option>
                            </select>
                        </div>
                        <div class="mb-3" v-if="restoreMode === 'replace'">
                            <label class="form-label fw-semibold">Select Company to Replace</label>
                            <select class="form-select" v-model="restoreReplaceId">
                                <option value="">-- Select --</option>
                                <option v-for="c in companyList" :key="c.id" :value="c.id">{{ c.name }}</option>
                            </select>
                        </div>
                    </div>
                    <div class="modal-footer border-0">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                        <button type="button" class="btn btn-success fw-semibold" @click="submitRestore()">
                            <i class="bi bi-check-lg me-1"></i> Restore
                        </button>
                    </div>
                </div>
            </div>
        </div>

        '''
    
    content = content[:pre_start] + new_login_view + '\n        ' + content[end_idx:]

    # ============================================================
    # 2. Add Vue data properties for company management
    # ============================================================
    data_injection = """
                // Company Management
                companyList: [],
                companySearch: '',
                companyForm: { id: null, name: '', code: '', address: '', gstin: '', contact: '', email: '' },
                deleteCompanyTarget: null,
                deleteConfirmName: '',
                restoreFile: null,
                restoreCompanyName: '',
                restoreMode: 'new',
                restoreReplaceId: '',"""
    
    content = content.replace("// Register state", data_injection + "\n                // Register state")

    # ============================================================
    # 3. Add Vue methods for company CRUD
    # ============================================================
    company_methods = """
        // ---------- Company Management ----------
        async fetchCompanies() {
            try {
                const res = await axios.get('/api/companies');
                this.companyList = res.data;
            } catch(err) {
                console.error('Error fetching companies:', err);
            }
        },
        formatDateTime(iso) {
            if (!iso) return '';
            try {
                const d = new Date(iso);
                return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) + ' ' + d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
            } catch(e) { return iso; }
        },
        showAddCompanyModal() {
            this.companyForm = { id: null, name: '', code: '', address: '', gstin: '', contact: '', email: '' };
            new bootstrap.Modal(document.getElementById('companyFormModal')).show();
        },
        showEditCompanyModal(comp) {
            this.companyForm = { id: comp.id, name: comp.name, code: comp.code || '', address: comp.address || '', gstin: comp.gstin || '', contact: comp.contact || '', email: comp.email || '' };
            new bootstrap.Modal(document.getElementById('companyFormModal')).show();
        },
        async saveCompany() {
            if (!this.companyForm.name.trim()) {
                alert('Company name is required.');
                return;
            }
            try {
                if (this.companyForm.id) {
                    await axios.put(`/api/companies/${this.companyForm.id}`, this.companyForm);
                } else {
                    await axios.post('/api/companies', this.companyForm);
                }
                bootstrap.Modal.getInstance(document.getElementById('companyFormModal'))?.hide();
                this.fetchCompanies();
            } catch(err) {
                alert(err.response?.data?.error || 'Error saving company.');
            }
        },
        async openCompanyDirect(companyId) {
            try {
                const res = await axios.post(`/api/companies/${companyId}/open`);
                if (res.data.success) {
                    this.navigate('dashboard');
                }
            } catch(err) {
                alert(err.response?.data?.error || 'Error opening company.');
            }
        },
        async backupCompany(companyId) {
            try {
                const res = await axios.post(`/api/companies/${companyId}/backup`);
                if (res.data.success) {
                    this.showToast(res.data.message, 'success');
                } else {
                    this.showToast(res.data.error || 'Backup cancelled.', 'warning');
                }
            } catch(err) {
                this.showToast(err.response?.data?.error || 'Backup failed.', 'warning');
            }
        },
        showDeleteCompanyModal(comp) {
            this.deleteCompanyTarget = comp;
            this.deleteConfirmName = '';
            new bootstrap.Modal(document.getElementById('deleteCompanyModal')).show();
        },
        async confirmDeleteCompany() {
            if (!this.deleteCompanyTarget) return;
            try {
                const res = await axios.delete(`/api/companies/${this.deleteCompanyTarget.id}`, {
                    data: { confirm_name: this.deleteConfirmName }
                });
                bootstrap.Modal.getInstance(document.getElementById('deleteCompanyModal'))?.hide();
                this.showToast(res.data.message, 'success');
                this.fetchCompanies();
            } catch(err) {
                alert(err.response?.data?.error || 'Delete failed.');
            }
        },
        handleCompanyRestore(event) {
            const file = event.target.files[0];
            if (!file) return;
            if (!file.name.endsWith('.db')) {
                alert('Please select a valid .db backup file.');
                event.target.value = '';
                return;
            }
            this.restoreFile = file;
            this.restoreCompanyName = file.name.replace('.db', '').replace(/_backup_.*/,'').replace(/_/g, ' ');
            this.restoreMode = 'new';
            this.restoreReplaceId = '';
            new bootstrap.Modal(document.getElementById('restoreCompanyModal')).show();
            event.target.value = '';
        },
        async submitRestore() {
            if (!this.restoreFile) { alert('No file selected.'); return; }
            if (!this.restoreCompanyName.trim()) { alert('Company name is required.'); return; }
            if (this.restoreMode === 'replace' && !this.restoreReplaceId) { alert('Select company to replace.'); return; }
            if (this.restoreMode === 'replace') {
                if (!confirm('WARNING: This will overwrite all data in the selected company. Continue?')) return;
            }
            const formData = new FormData();
            formData.append('file', this.restoreFile);
            formData.append('mode', this.restoreMode);
            formData.append('company_name', this.restoreCompanyName);
            if (this.restoreMode === 'replace') formData.append('replace_id', this.restoreReplaceId);
            try {
                const res = await axios.post('/api/companies/restore', formData, { headers: {'Content-Type': 'multipart/form-data'} });
                bootstrap.Modal.getInstance(document.getElementById('restoreCompanyModal'))?.hide();
                this.showToast(res.data.message, 'success');
                this.restoreFile = null;
                this.fetchCompanies();
            } catch(err) {
                alert(err.response?.data?.error || 'Restore failed.');
            }
        },
"""
    
    content = content.replace("// ---------- System Operations ----------", company_methods + "\n        // ---------- System Operations ----------")

    # ============================================================
    # 4. Add computed property for filtered companies
    # ============================================================
    computed_injection = """
        filteredCompanies() {
            if (!this.companySearch) return this.companyList;
            const q = this.companySearch.toLowerCase();
            return this.companyList.filter(c => 
                c.name.toLowerCase().includes(q) || 
                (c.code && c.code.toLowerCase().includes(q)) ||
                (c.gstin && c.gstin.toLowerCase().includes(q))
            );
        },"""
    content = content.replace("filteredItems() {", computed_injection + "\n        filteredItems() {")

    # ============================================================
    # 5. Update navigate('login') to fetch companies
    # ============================================================
    # In the navigate method, add company fetching when going to login
    content = content.replace(
        "} else if (view === 'purchase_register') {",
        "} else if (view === 'login') {\n                this.fetchCompanies();\n            } else if (view === 'purchase_register') {"
    )

    # ============================================================
    # 6. Update mounted() to fetch companies on startup
    # ============================================================
    content = content.replace(
        "this.fetchDashboardStats();",
        "this.fetchCompanies();\n        this.fetchDashboardStats();"
    )

    # ============================================================
    # 7. Add hover style for company cards
    # ============================================================
    card_style = """
        .company-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.12) !important;
        }
    """
    content = content.replace(".print-only-header { display: none; }", ".print-only-header { display: none; }\n" + card_style)

    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend company management patch applied successfully.")


if __name__ == '__main__':
    patch()
