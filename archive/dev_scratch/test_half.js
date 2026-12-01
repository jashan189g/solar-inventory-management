
const { createApp } = Vue;

createApp({
    data() {
        return {
                
                // Company Management
                companyList: [],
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

            reports: null,
            reportsLoading: false,
            reportFilter: {
                from: '',
                to: '',
                party_id: 'ALL',
                type: 'ALL',
                quick: 'this_month'
            },

                companySearch: '',
                companyForm: { id: null, name: '', code: '', address: '', gstin: '', contact: '', email: '' },
                deleteCompanyTarget: null,
                deleteConfirmName: '',
                restoreFile: null,
                restoreCompanyName: '',
                restoreMode: 'new',
                restoreReplaceId: '',
                // Register state
                purchaseRegisterSearch: '',
                purchaseRegisterList: [],
                selectedPurchaseRegister: null,
                selectedSerialHistory: null,
            currentView: 'login', // 'dashboard', 'items', 'parties', 'purchases', 'new_purchase', 'purchase_detail'
            
            // Stats
            stats: {
                total_purchases: 0,
                total_suppliers: 0,
                total_items: 0,
                total_serials: 0,
                total_panel_qty: 0,
                total_inverter_qty: 0
            },

            // Data lists
            items: [],
            parties: [],
            purchases: [],
            selectedPurchase: null,
            nextPurchaseNumber: 'PUR-000001',

            // Searches & Filters
            itemSearch: '',
            itemTypeFilter: '',
            itemStatusFilter: '',

            partySearch: '',
            partyTypeFilter: '',
            partyStatusFilter: '',

            purchaseSearch: '',

            // Modals
            itemModal: {
                show: false,
                id: null,
                form: {
                    item_name: '',
                    item_type: 'Panel',
                    watt_capacity: '',
                    dcr: 'Yes',
                    serial_required: 1,
                    status: 'Active'
                }
            },
            partyModal: {
                show: false,
                id: null,
                form: {
                    party_name: '',
                    party_type: 'Supplier',
                    mobile: '',
                    gst_number: '',
                    address: '',
                    status: 'Active'
                }
            },
            serialsModal: {
                show: false,
                itemName: '',
                list: [],
                search: ''
            },

            // Purchase Form State
            isSaving: false,
            purchaseForm: {
                id: null,
                supplier_id: null,
                purchase_date: new Date().toISOString().split('T')[0],
                invoice_number: '',
                do_number: '',
                description: '',
                items: [
                    {
                        item_id: null,
                        item_config: null,
                        quantity: 1,
                        raw_serials: ''
                    }
                ]
            },

            // Sales State
            sales: [],
            saleSearch: '',
            selectedSale: null,
            serialSearchQuery: '',
            serialSearchResult: null,
            serialSearchLoading: false,

            saleForm: {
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

            // Toast Alert
            toast: {
                show: false,
                message: '',
                type: 'success'
            }
        };
    },
    computed: {
        
        filteredCompanies() {
            if (!this.companySearch) return this.companyList;
            const q = this.companySearch.toLowerCase();
            return this.companyList.filter(c => 
                c.name.toLowerCase().includes(q) || 
                (c.code && c.code.toLowerCase().includes(q)) ||
                (c.gstin && c.gstin.toLowerCase().includes(q))
            );
        },
        filteredItems() {
            return this.items.filter(it => {
                const matchesSearch = !this.itemSearch || 
                    it.item_name.toLowerCase().includes(this.itemSearch.toLowerCase()) ||
                    it.watt_capacity.toLowerCase().includes(this.itemSearch.toLowerCase());
                const matchesType = !this.itemTypeFilter || it.item_type === this.itemTypeFilter;
                const matchesStatus = !this.itemStatusFilter || it.status === this.itemStatusFilter;
                return matchesSearch && matchesType && matchesStatus;
            });
        },
        activeItemOptions() {
            return this.items.filter(i => i.status === 'Active');
        },
        filteredParties() {
            return this.parties.filter(p => {
                const q = this.partySearch.toLowerCase();
                const matchesSearch = !this.partySearch || 
                    p.party_name.toLowerCase().includes(q) ||
                    (p.mobile && p.mobile.includes(q)) ||
                    (p.gst_number && p.gst_number.toLowerCase().includes(q)) ||
                    (p.address && p.address.toLowerCase().includes(q));
                const matchesType = !this.partyTypeFilter || p.party_type === this.partyTypeFilter;
                const matchesStatus = !this.partyStatusFilter || p.status === this.partyStatusFilter;
                return matchesSearch && matchesType && matchesStatus;
            });
        },
        supplierOptions() {
            return this.parties.filter(p => p.party_type === 'Supplier' && p.status === 'Active');
        },
        filteredModalSerials() {
            if (!this.serialsModal.search) return this.serialsModal.list;
            const q = this.serialsModal.search.toLowerCase();
            return this.serialsModal.list.filter(s => s.serial_number.toLowerCase().includes(q));
        },
        getActivePartiesForSaleType() {
            const type = this.saleForm.sale_type;
            return this.parties.filter(p => p.party_type === type && p.status === 'Active');
        }
    },
    mounted() {
        this.fetchCompanies();
        this.fetchDashboardStats();
        this.fetchItems();
        this.fetchParties();
        this.fetchPurchases();
        this.fetchSales();
        this.fetchNextPurchaseNumber();
    },
    methods: {
        showToast(msg, type = 'success') {
            this.toast.message = msg;
            this.toast.type = type;
            this.toast.show = true;
            setTimeout(() => {
                this.toast.show = false;
            }, 4000);
        },
        formatIndian(isoDate) {
            if (!isoDate) return '';
            const parts = isoDate.split('-');
            if (parts.length === 3) return `${parts[2]}-${parts[1]}-${parts[0]}`;
            return isoDate;
        },
        navigate(view) {
            this.currentView = view;
            if (view === 'purchases') {
                this.fetchPurchases();
            } else if (view === 'new_purchase') {
                this.fetchNextPurchaseNumber();
                this.resetPurchaseForm();
            } else if (view === 'dashboard') {
                this.fetchCompanies();
        this.fetchDashboardStats();
                this.fetchPurchases();
                this.fetchSales();
            
            } else if (view === 'login') {
                this.fetchCompanies();
            } else if (view === 'purchase_register') {
                this.fetchPurchaseRegister();
            } else if (view === 'sales') {
                this.fetchSales();
            } else if (view === 'items') {
                this.fetchItems();
            } else if (view === 'parties') {
                this.fetchParties();
                                    } else if (view === 'returns') {
                this.fetchCustomerReturns();
                this.fetchStockDamages();
                this.fetchSupplierReplacements();
                this.fetchCustomerReplacements();
                this.fetchReturnsStats();
            } else if (view === 'reports') {
                if (!this.reportFilter.from) {
                    this.applyQuickFilter();
                }
                this.fetchReports();
            } else if (view === 'new_sale') {
                this.saleForm = {
                    sale_type: 'Customer',
                    party_id: null,
                    sale_date: new Date().toISOString().split('T')[0],
                    invoice_number: '',
                    address: '',
                    description: '',
                    items: [{ item_id: null, item_config: null, quantity: 1, raw_serials: '', validated_serials: [] }]
                };
                this.fetchItems();
                this.fetchParties();
            }
        },

        // ---------- API Fetches ----------
        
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
        resetReportFilter() {
            this.reportFilter.party_id = 'ALL';
            this.reportFilter.type = 'ALL';
            this.applyQuickFilter();
            this.fetchReports();
        },
        exportReportsToExcel() {
            if (!this.reports || !this.reports.ledger) return;
            let csv = 'Date,Type,Party,Party Type,Item,Qty\n';
            this.reports.ledger.forEach(r => {
                csv += `${this.formatDateDisplay(r.date)},${r.type},"${r.party_name}","${r.party_type}","${r.item}",${r.qty}\n`;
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
        },

        async fetchDashboardStats() {
            try {
                const res = await axios.get('/api/dashboard/stats');
                this.stats = res.data;
            } catch (err) {
                console.error(err);
            }
        },
        async fetchItems() {
            try {
                const res = await axios.get('/api/items');
                this.items = res.data;
            } catch (err) {
                console.error(err);
            }
        },
        async fetchParties() {
            try {
                const res = await axios.get('/api/parties');
                this.parties = res.data;
            } catch (err) {
                console.error(err);
            }
        },
        
        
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
                    this.fetchItems();
                    this.fetchParties();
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

        // ---------- System Operations ----------
        
        exportTableToCSV(tableId, filename) {
            let csv = [];
            let rows = document.querySelectorAll('#' + tableId + ' tr');
            
            for (let i = 0; i < rows.length; i++) {
                let row = [], cols = rows[i].querySelectorAll('td, th');
                
                for (let j = 0; j < cols.length; j++) {
                    // avoid actions column usually the last one, wait, we can just check class
                    if (cols[j].innerText.includes('Actions') || cols[j].querySelector('.dropdown') || cols[j].querySelector('.d-flex.gap-1')) continue;
                    let data = cols[j].innerText.replace(/(\r\n|\n|\r)/gm, ' ').trim();
                    data = data.replace(/"/g, '""');
                    row.push('"' + data + '"');
                }
                if (row.length > 0) csv.push(row.join(','));
            }

            let csvFile = new Blob([csv.join('\n')], {type: 'text/csv'});
            let downloadLink = document.createElement('a');
            downloadLink.download = filename;
            downloadLink.href = window.URL.createObjectURL(csvFile);
            downloadLink.style.display = 'none';
            document.body.appendChild(downloadLink);
            downloadLink.click();
            document.body.removeChild(downloadLink);
        },
        printPage() {
            window.print();
        },
    
        async backupData() {
            try {
                this.showToast('Please select a folder to save your backup...', 'primary');
                const res = await axios.post('/api/backup_local');
                if (res.data.success) {
                    this.showToast(res.data.message, 'success');
                }
            } catch (err) {
                this.showToast(err.response?.data?.error || 'Backup cancelled or failed.', 'warning');
            }
        },
    
        async handleRestoreFile(event) {
            const file = event.target.files[0];
            if (!file) return;
            
            if (!file.name.endsWith('.db')) {
                alert('Please select a valid .db file format.');
                event.target.value = '';
                return;
            }

            if (!confirm('WARNING: Restoring will overwrite all current company data! Are you absolutely sure you want to proceed?')) {
                event.target.value = '';
                return;
            }

            const formData = new FormData();
            formData.append('file', file);

            try {
                const res = await axios.post('/api/restore', formData, {
                    headers: {
                        'Content-Type': 'multipart/form-data'
                    }
                });
                alert(res.data.message);
                window.location.reload();
            } catch (err) {
                alert(err.response?.data?.error || 'Failed to restore database.');
            } finally {
                event.target.value = '';
            }
        },
        exitApp() { this.navigate('login'); },
        async _old_exitApp() {
            if (!confirm('Are you sure you want to exit the application?')) return;
            try {
                await axios.post('/api/exit');
                // The backend will shutdown the process.
                document.body.innerHTML = '<div style="display:flex;justify-content:center;align-items:center;height:100vh;font-family:sans-serif;flex-direction:column;"><h2>Application Closed</h2><p>You can now safely close this window.</p></div>';
                // Try to close window if supported
                setTimeout(() => window.close(), 1000);
            } catch (err) {
                console.error("Exit failed:", err);
            }
        },
async fetchPurchases() {
            try {
                const res = await axios.get('/api/purchases', {
                    params: { search: this.purchaseSearch }
                });
                this.purchases = res.data;
            } catch (err) {
                console.error(err);
            }
        },
        async fetchNextPurchaseNumber() {
            try {
                const res = await axios.get('/api/purchases/next_number');
                this.nextPurchaseNumber = res.data.next_purchase_number;
            } catch (err) {
/* TRUNCATED */