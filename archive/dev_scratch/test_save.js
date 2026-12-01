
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
                console.error(err);
            }
        },

        // ---------- Item Master Operations ----------
        openItemModal(item = null) {
            if (item) {
                this.itemModal.id = item.id;
                this.itemModal.form = {
                    item_name: item.item_name,
                    item_type: item.item_type,
                    watt_capacity: item.watt_capacity,
                    dcr: item.dcr,
                    serial_required: item.serial_required,
                    status: item.status
                };
            } else {
                this.itemModal.id = null;
                this.itemModal.form = {
                    item_name: '',
                    item_type: 'Panel',
                    watt_capacity: '540W',
                    dcr: 'Yes',
                    serial_required: 1,
                    status: 'Active'
                };
            }
            this.itemModal.show = true;
        },
        onItemModalTypeChange() {
            if (this.itemModal.form.item_type === 'Inverter') {
                this.itemModal.form.dcr = 'Not Applicable';
                this.itemModal.form.serial_required = 1;
                if (!this.itemModal.form.watt_capacity || this.itemModal.form.watt_capacity.includes('W')) {
                    this.itemModal.form.watt_capacity = '10KW';
                }
            } else {
                if (this.itemModal.form.dcr === 'Not Applicable') {
                    this.itemModal.form.dcr = 'Yes';
                }
                this.itemModal.form.serial_required = this.itemModal.form.dcr === 'Yes' ? 1 : 0;
            }
        },
        onItemModalDcrChange() {
            if (this.itemModal.form.item_type === 'Panel') {
                this.itemModal.form.serial_required = this.itemModal.form.dcr === 'Yes' ? 1 : 0;
            }
        },
        async saveItem() {
            const f = this.itemModal.form;
            if (!f.item_name.trim()) return alert('Item Name is required');
            if (!f.watt_capacity.trim()) return alert('Watt / Capacity is required');

            try {
                if (this.itemModal.id) {
                    await axios.put(`/api/items/${this.itemModal.id}`, f);
                    this.showToast('Item updated successfully.');
                } else {
                    await axios.post('/api/items', f);
                    this.showToast('Item created successfully.');
                }
                this.itemModal.show = false;
                this.fetchItems();
                this.fetchCompanies();
        this.fetchDashboardStats();
            } catch (err) {
                alert(err.response?.data?.error || 'Error saving item');
            }
        },
        async confirmDeleteItem(item) {
            if (confirm(`Are you sure you want to delete item "${item.item_name}"?`)) {
                try {
                    await axios.delete(`/api/items/${item.id}`);
                    this.showToast(`Item "${item.item_name}" deleted.`);
                    this.fetchItems();
                    this.fetchCompanies();
        this.fetchDashboardStats();
                } catch (err) {
                    alert(err.response?.data?.error || 'Could not delete item.');
                }
            }
        },

        // ---------- Party Master Operations ----------
        openPartyModal(party = null) {
            if (party) {
                this.partyModal.id = party.id;
                this.partyModal.form = {
                    party_name: party.party_name,
                    party_type: party.party_type,
                    mobile: party.mobile || '',
                    gst_number: party.gst_number || '',
                    address: party.address || '',
                    status: party.status
                };
            } else {
                this.partyModal.id = null;
                this.partyModal.form = {
                    party_name: '',
                    party_type: 'Supplier',
                    mobile: '',
                    gst_number: '',
                    address: '',
                    status: 'Active'
                };
            }
            this.partyModal.show = true;
        },
        async saveParty() {
            const f = this.partyModal.form;
            if (!f.party_name.trim()) return alert('Party Name is required');

            try {
                if (this.partyModal.id) {
                    await axios.put(`/api/parties/${this.partyModal.id}`, f);
                    this.showToast('Party updated successfully.');
                } else {
                    await axios.post('/api/parties', f);
                    this.showToast('Party created successfully.');
                }
                this.partyModal.show = false;
                this.fetchParties();
                this.fetchCompanies();
        this.fetchDashboardStats();
            } catch (err) {
                alert(err.response?.data?.error || 'Error saving party');
            }
        },
        async confirmDeleteParty(party) {
            if (confirm(`Are you sure you want to delete party "${party.party_name}"?`)) {
                try {
                    await axios.delete(`/api/parties/${party.id}`);
                    this.showToast(`Party "${party.party_name}" deleted.`);
                    this.fetchParties();
                    this.fetchCompanies();
        this.fetchDashboardStats();
                } catch (err) {
                    alert(err.response?.data?.error || 'Could not delete party.');
                }
            }
        },

        // ---------- Purchase Form Operations ----------
        resetPurchaseForm() {
            this.purchaseForm = {
                id: null,
                supplier_id: this.supplierOptions.length > 0 ? this.supplierOptions[0].id : null,
                purchase_date: new Date().toISOString().split('T')[0],
                invoice_number: '',
                do_number: '',
                description: '',
                items: [
                    {
                        item_id: null,
                        item_config: null,
                        quantity: 1,
                        raw_serials: '',
                        parsedSerials: [],
                        serialsParsed: false,
                        bulkWatt: '',
                        bulkModel: '',
                        bulkCapacity: ''
                    }
                ]
            };
        },
        addPurchaseItemRow() {
            this.purchaseForm.items.push({
                item_id: null,
                item_config: null,
                quantity: 1,
                raw_serials: '',
                parsedSerials: [],
                serialsParsed: false,
                bulkWatt: '',
                bulkModel: '',
                bulkCapacity: ''
            });
        },
        removePurchaseItemRow(idx) {
            if (this.purchaseForm.items.length > 1) {
                this.purchaseForm.items.splice(idx, 1);
            }
        },
        onItemSelectionChange(pItem) {
            if (!pItem.item_id) {
                pItem.item_config = null;
                pItem.raw_serials = '';
                pItem.parsedSerials = [];
                pItem.serialsParsed = false;
                return;
            }
            const found = this.items.find(i => i.id === pItem.item_id);
            if (found) {
                pItem.item_config = found;
                pItem.raw_serials = '';
                pItem.parsedSerials = [];
                pItem.serialsParsed = false;
            }
        },
        parseSerials(pItem) {
            if (!pItem.raw_serials) return;
            const lines = pItem.raw_serials.split('\n').map(s => s.trim()).filter(s => s.length > 0);
            pItem.parsedSerials = lines.map(sn => ({serial: sn, watt: '', inverter_model: '', capacity: ''}));
            pItem.serialsParsed = true;
        },
        setAllWatt(pItem) {
            if (!pItem.bulkWatt || !pItem.parsedSerials) return;
            pItem.parsedSerials.forEach(ps => { ps.watt = pItem.bulkWatt; });
        },
        setAllModel(pItem) {
            if (!pItem.bulkModel || !pItem.parsedSerials) return;
            pItem.parsedSerials.forEach(ps => { ps.inverter_model = pItem.bulkModel; });
        },
        setAllCapacity(pItem) {
            if (!pItem.bulkCapacity || !pItem.parsedSerials) return;
            pItem.parsedSerials.forEach(ps => { ps.capacity = pItem.bulkCapacity; });
        },        getSerialLinesCount(rawText) {
            if (!rawText) return 0;
            return rawText.split('\n').filter(s => s.trim().length > 0).length;
        },
        findLocalDuplicates(rawText) {
            if (!rawText) return [];
            const lines = rawText.split('\n').map(s => s.trim().toLowerCase()).filter(s => s.length > 0);
            const seen = new Set();
            const dups = new Set();
            for (let l of lines) {
                if (seen.has(l)) dups.add(l);
                seen.add(l);
            }
            return Array.from(dups);
        },
        getSerialBadgeClass(pItem) {
            const count = this.getSerialLinesCount(pItem.raw_serials);
            const req = pItem.quantity || 0;
            if (count === req && req > 0) return 'bg-success text-white';
            if (count > req) return 'bg-danger text-white';
            return 'bg-warning text-dark';
        },
        async savePurchase() {
            // 1. Supplier is required
            if (!this.purchaseForm.supplier_id) {
                return alert('Please select a Supplier.');
            }

            // 2. Purchase date is required
            if (!this.purchaseForm.purchase_date) {
                return alert('Please select a Purchase Date.');
            }

            // 3. At least one item required
            if (this.purchaseForm.items.length === 0) {
                return alert('Please add at least one item.');
            }

            // Validate all items
            const payloadItems = [];
            for (let i = 0; i < this.purchaseForm.items.length; i++) {
                const it = this.purchaseForm.items[i];
                if (!it.item_id) {
                    return alert(`Please select an Item for row #${i + 1}.`);
                }

                const qty = parseInt(it.quantity) || 0;
                // 4. Quantity must be greater than zero
                if (qty <= 0) {
                    return alert(`Quantity must be greater than zero for row #${i + 1}.`);
                }

                const serials = it.raw_serials 
                    ? it.raw_serials.split('\n').map(s => s.trim()).filter(s => s.length > 0) 
                    : [];

                if (it.item_config && it.item_config.serial_required) {
                    // Auto-parse if not yet parsed (user may not have clicked Parse button)
                    if (!it.serialsParsed) {
                        this.parseSerials(it);
                    }
                    if (!it.parsedSerials || it.parsedSerials.length === 0) {
                        return alert(`Please enter serial numbers for row #${i + 1}.`);
                    }
                    const entryCount = it.parsedSerials.length;
                    if (entryCount !== qty) {
                        return alert(`${qty} serial numbers required for row #${i + 1}. Only ${entryCount} entered.`);
                    }
                    const sns = it.parsedSerials.map(se => se.serial.trim().toLowerCase());
                    const dupSet = new Set();
                    const dups = [];
                    sns.forEach(s => { if (dupSet.has(s)) dups.push(s); dupSet.add(s); });
                    if (dups.length > 0) {
                        return alert(`Duplicate serial numbers in row #${i + 1}: ${dups.join(', ')}`);
                    }
                }

                // Build serial data with watt/model
                let serial_data = [];
                if (it.item_config && it.item_config.serial_required && it.parsedSerials) {
                    serial_data = it.parsedSerials.map(se => ({
                        serial: se.serial.trim(),
                        watt: se.watt || '',
                        inverter_model: se.inverter_model || '',
                        capacity: se.capacity || ''
                    }));
                }

                payloadItems.push({
                    item_id: it.item_id,
                    quantity: qty,
                    serial_numbers: serial_data
                });
            }

            this.isSaving = true;
            try {
                let res;
                if (this.purchaseForm.id) {
                    res = await axios.put(`/api/purchases/${this.purchaseForm.id}`, {
                        supplier_id: this.purchaseForm.supplier_id,
                        purchase_date: this.purchaseForm.purchase_date,
                        invoice_number: this.purchaseForm.invoice_number,
                        do_number: this.purchaseForm.do_number,
                        description: this.purchaseForm.description,
                        items: payloadItems
                    });
                } else {
                    res = await axios.post('/api/purchases', {
                        supplier_id: this.purchaseForm.supplier_id,
                        purchase_date: this.purchaseForm.purchase_date,
                        invoice_number: this.purchaseForm.invoice_number,
                        do_number: this.purchaseForm.do_number,
                        description: this.purchaseForm.description,
                        items: payloadItems
                    });
                }

                this.showToast(res.data.message || 'Purchase saved successfully.');
                const newId = res.data.purchase_id;
                this.navigate('purchases');
                // Open created/edited purchase details
                if (newId) {
                    this.openPurchaseDetail(newId);
                }
            } catch (err) {
                const errMsg = err.response?.data?.error || 'Error saving purchase';
                alert(errMsg);
            } finally {
                this.isSaving = false;
            }
        },

        // ---------- Purchase Details Operations ----------
        async openPurchaseDetail(purId) {
            try {
                const res = await axios.get(`/api/purchases/${purId}`);
                this.selectedPurchase = res.data;
                this.currentView = 'purchase_detail';
            } catch (err) {
                alert('Could not load purchase details.');
            }
        },
        async editPurchase(purId) {
            try {
                const res = await axios.get(`/api/purchases/${purId}`);
                const pur = res.data;
                this.purchaseForm = {
                    id: pur.id,
                    supplier_id: pur.supplier_id,
                    purchase_date: pur.purchase_date,
                    invoice_number: pur.invoice_number || '',
                    do_number: pur.do_number || '',
                    description: pur.description || '',
                    items: pur.items.map(it => ({
                        item_id: it.item_id,
                        item_config: this.items.find(i => i.id === it.item_id),
                        quantity: it.quantity,
                        raw_serials: (it.serial_numbers || []).join('\n')
                    }))
                };
                this.currentView = 'new_purchase';
            } catch (err) {
                alert('Could not load purchase for editing.');
            }
        },
        async deletePurchase(purId) {
            if (!confirm('Are you sure you want to completely delete this purchase? This action cannot be undone.')) return;
            try {
                const res = await axios.delete(`/api/purchases/${purId}`);
                if (res.data.success) {
                    this.showToast('Purchase deleted successfully.');
                    this.fetchPurchases();
                    this.fetchCompanies();
        this.fetchDashboardStats();
                    this.navigate('purchases');
                }
            } catch (err) {
                alert(err.response?.data?.error || 'Error deleting purchase.');
            }
        },
        async viewSerialNumbers(purId, item) {
            try {
                const res = await axios.get(`/api/purchases/${purId}/items/${item.item_id}/serials`);
                this.serialsModal.itemName = `${item.item_name} (${item.watt_capacity})`;
                this.serialsModal.list = res.data;
                this.serialsModal.search = '';
                this.serialsModal.show = true;
            } catch (err) {
                alert('Error loading serial numbers.');
            }
        },
        // ---------- Sales Operations ----------
        async fetchSales() {
            try {
                const res = await axios.get('/api/sales', { params: { q: this.saleSearch } });
                this.sales = res.data;
            } catch (err) {
                console.error("Error fetching sales:", err);
            }
        },
        async openSaleDetail(id) {
            try {
                const res = await axios.get(`/api/sales/${id}`);
                this.selectedSale = res.data;
                this.navigate('sale_detail');
            } catch (err) {
                alert('Sale not found or error loading details.');
            }
        },
        async editSale(saleOrId) {
            try {
                let id = saleOrId.id || saleOrId;
                const res = await axios.get(`/api/sales/${id}`);
                const s = res.data;
                this.saleForm = {
                    id: s.id,
                    sale_number: s.sale_number,
                    sale_type: s.sale_type,
                    party_id: s.party_id,
                    sale_date: s.sale_date,
                    invoice_number: s.invoice_number,
                    address: s.address,
                    description: s.description,
                    items: s.items.map(it => ({
                        item_id: it.item_id,
                        item_config: this.items.find(i => i.id === it.item_id),
                        quantity: it.quantity,
                        raw_serials: it.raw_serials,
                        validated_serials: [] // Will be re-validated if user edits
                    }))
                };
                this.currentView = 'new_sale';
            } catch (err) {
                alert('Sale not found or error loading details for editing.');
            }
        },
        async deleteSale(id) {
            if (!confirm("Are you sure you want to delete this sale? This action cannot be undone.")) return;
            try {
                await axios.delete(`/api/sales/${id}`);
                this.showToast('Sale deleted successfully.');
                if (this.currentView === 'sale_detail' && this.selectedSale?.id === id) {
                    this.navigate('sales');
                } else {
                    this.fetchSales();
                }
            } catch (err) {
                alert(err.response?.data?.error || 'Failed to delete sale.');
            }
        },
        onSaleTypeChange() {
            this.saleForm.party_id = null;
        },
        onSalePartyChange() {
            const partyId = this.saleForm.party_id;
            const party = this.parties.find(p => p.id === partyId);
            if (party && party.address) {
                this.saleForm.address = party.address;
            } else {
                this.saleForm.address = '';
            }
        },
        addSaleItemRow() {
            this.saleForm.items.push({
                item_id: null,
                item_config: null,
                quantity: 1,
                raw_serials: '',
                validated_serials: []
            });
        },
        removeSaleItemRow(idx) {
            if (this.saleForm.items.length > 1) {
                this.saleForm.items.splice(idx, 1);
            }
        },
        onSaleItemSelectionChange(row) {
            const item = this.items.find(i => i.id === row.item_id);
            row.item_config = item || null;
            row.raw_serials = '';
            row.validated_serials = [];
        },
        getSerialLinesCount(text) {
            if (!text) return 0;
            return text.split('\n').map(s => s.trim()).filter(s => s).length;
        },
        getSaleSerialBadgeClass(row) {
            const count = this.getSerialLinesCount(row.raw_serials);
            if (count === 0) return 'text-secondary';
            if (count === Number(row.quantity)) return 'text-success';
            return 'text-danger';
        },
        async validateSaleSerials(row) {
            if (!row.raw_serials) {
                row.validated_serials = [];
                return;
            }
            const lines = row.raw_serials.split('\n').map(s => s.trim()).filter(s => s);
            if (lines.length === 0) {
                row.validated_serials = [];
                return;
            }
            try {
                const res = await axios.post('/api/serials/validate', { serials: lines });
                row.validated_serials = res.data.results || [];
            } catch (err) {
                console.error("Error validating serials:", err);
            }
        },
        async saveSale() {
            if (!this.saleForm.sale_type) return alert("Please select Sale Type");
            if (!this.saleForm.party_id) return alert("Please select a Party");
            if (!this.saleForm.sale_date) return alert("Please select Sale Date");

            for (let i = 0; i < this.saleForm.items.length; i++) {
                const it = this.saleForm.items[i];
                if (!it.item_id) return alert(`Please select an item in row ${i + 1}`);
                if (!it.quantity || it.quantity <= 0) return alert(`Quantity must be > 0 in row ${i + 1}`);

                if (it.item_config && it.item_config.serial_required) {
                    const count = this.getSerialLinesCount(it.raw_serials);
                    if (count !== Number(it.quantity)) {
                        return alert(`Row ${i + 1} (${it.item_config.item_name}): ${it.quantity} serial numbers are required. Only ${count} entered.`);
                    }
                    // Check if any serial is already sold
                    if (it.validated_serials) {
                        const sold = it.validated_serials.filter(v => v.status === 'Sold');
                        if (sold.length > 0) {
                            return alert(`Row ${i + 1}: Serial ${sold[0].serial_number} has already been sold!`);
                        }
                    }
                }
            }

            const payloadItems = this.saleForm.items.map(it => {
                let sers = [];
                if (it.item_config && it.item_config.serial_required && it.raw_serials) {
                    sers = it.raw_serials.split('\n').map(s => s.trim()).filter(s => s);
                }
                return {
                    item_id: it.item_id,
                    quantity: Number(it.quantity),
                    serial_numbers: sers
                };
            });

            this.isSaving = true;
            try {
                const payload = {
                    sale_type: this.saleForm.sale_type,
                    party_id: this.saleForm.party_id,
                    sale_date: this.saleForm.sale_date,
                    invoice_number: this.saleForm.invoice_number,
                    address: this.saleForm.address,
                    description: this.saleForm.description,
                    items: payloadItems
                };
                let res;
                if (this.saleForm.id) {
                    res = await axios.put(`/api/sales/${this.saleForm.id}`, payload);
                    this.showToast(res.data.message || 'Sale updated successfully.');
                } else {
                    res = await axios.post('/api/sales', payload);
                    this.showToast(res.data.message || 'Sale saved successfully.');
                }
                
                const finalSaleId = res.data.sale_id || this.saleForm.id;
                
                // Reset form
                this.saleForm = {
                    sale_type: 'Customer',
                    party_id: null,
                    sale_date: new Date().toISOString().split('T')[0],
                    invoice_number: '',
                    address: '',
                    description: '',
                    items: [{ item_id: null, item_config: null, quantity: 1, raw_serials: '', validated_serials: [] }]
                };
                
                this.navigate('sales');
                if (finalSaleId) {
                    this.openSaleDetail(finalSaleId);
                }
            } catch (err) {
                alert(err.response?.data?.error || 'Failed to save sale.');
            } finally {
                this.isSaving = false;
            }
        },

        // ---------- Serial Search Operations ----------
        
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
        async searchSerial() {
            if (!this.serialSearchQuery) return;
            this.serialSearchLoading = true;
            this.serialSearchResult = null;
            try {
                const res = await axios.get('/api/search/serial', { params: { q: this.serialSearchQuery } });
                if (res.data === null || res.data === "") {
                    this.serialSearchResult = false; // Not found
                } else {
                    this.serialSearchResult = res.data;
                }
            } catch (err) {
                console.error("Search error:", err);
                alert("Error searching for serial number.");
            } finally {
                this.serialSearchLoading = false;
            }
        },
        copyAllSerials() {
            if (!this.serialsModal.list || this.serialsModal.list.length === 0) return;
            const text = this.serialsModal.list.map(s => s.serial_number).join('\n');
            navigator.clipboard.writeText(text).then(() => {
                this.showToast(`Copied ${this.serialsModal.list.length} serial numbers to clipboard.`);
            }).catch(() => {
                alert('Failed to copy to clipboard.');
            });
        }
    }
}).mount('#app');
