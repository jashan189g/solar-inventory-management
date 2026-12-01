import os

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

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

    if "async fetchCustomerReturns()" not in content:
        idx = content.find("async fetchReports() {")
        if idx != -1:
            content = content[:idx] + vue_methods + "\n        " + content[idx:]
            print("Methods injected")
        else:
            print("ERROR: Could not find insertion point")

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    patch()
