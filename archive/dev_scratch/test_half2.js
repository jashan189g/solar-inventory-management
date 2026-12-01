createApp({
    methods: {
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
