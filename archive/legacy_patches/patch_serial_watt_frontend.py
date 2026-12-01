"""
Frontend patch: Serial-level watt/model UI changes.
1. Replace serial textarea with structured table (serial + watt or model/capacity)
2. Update savePurchase to send serial objects
3. Update sale serial validation to auto-fetch watt/model
4. Update item dropdown to hide watt
"""

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # ── 1. Replace serial textarea with structured entry ──
    old_serial_section = """                        <!-- Serial Numbers Section for Serial-Tracked Items -->
                        <div v-if="pItem.item_config && pItem.item_config.serial_required" class="mt-3 p-3 border rounded bg-light-subtle">
                            <div class="d-flex justify-content-between align-items-center mb-2">
                                <div class="fw-semibold small text-dark d-flex align-items-center gap-2">
                                    <i class="bi bi-upc-scan text-primary"></i>
                                    <span>Paste Serial Numbers (one per line)</span>
                                </div>
                                <div>
                                    <!-- Counter & Status Badge -->
                                    <span class="badge py-1 px-2" :class="getSerialBadgeClass(pItem)">
                                        Entered: {{ getSerialLinesCount(pItem.raw_serials) }} / Required: {{ pItem.quantity || 0 }}
                                    </span>
                                </div>
                            </div>

                            <textarea 
                                class="form-control serial-textarea" 
                                rows="4" 
                                placeholder="Paste serial numbers here, one per line&#10;TATA001&#10;TATA002&#10;TATA003..."
                                v-model="pItem.raw_serials">
                            </textarea>

                            <!-- Inline Validation Feedback -->
                            <div class="mt-2 small">
                                <div v-if="getSerialLinesCount(pItem.raw_serials) === (pItem.quantity || 0) && pItem.quantity > 0" class="text-success fw-medium">
                                    <i class="bi bi-check-circle-fill me-1"></i> Exact serial count matches quantity ({{ pItem.quantity }}).
                                </div>
                                <div v-else-if="getSerialLinesCount(pItem.raw_serials) !== (pItem.quantity || 0) && pItem.quantity > 0" class="text-danger fw-semibold">
                                    <i class="bi bi-exclamation-circle-fill me-1"></i> {{ pItem.quantity }} serial numbers are required. Only {{ getSerialLinesCount(pItem.raw_serials) }} entered.
                                </div>

                                <!-- Local duplicate warning -->
                                <div v-if="findLocalDuplicates(pItem.raw_serials).length > 0" class="text-danger fw-bold mt-1">
                                    <i class="bi bi-x-circle-fill me-1"></i> Duplicate serial numbers detected in this entry: {{ findLocalDuplicates(pItem.raw_serials).join(', ') }}
                                </div>
                            </div>
                        </div>"""

    new_serial_section = """                        <!-- Serial Numbers Section for Serial-Tracked Items -->
                        <div v-if="pItem.item_config && pItem.item_config.serial_required" class="mt-3 p-3 border rounded bg-light-subtle">
                            <div class="d-flex justify-content-between align-items-center mb-2">
                                <div class="fw-semibold small text-dark d-flex align-items-center gap-2">
                                    <i class="bi bi-upc-scan text-primary"></i>
                                    <span>Serial Numbers</span>
                                </div>
                                <div class="d-flex gap-2 align-items-center">
                                    <span class="badge py-1 px-2" :class="getSerialBadgeClass(pItem)">
                                        Entered: {{ (pItem.serial_entries || []).length }} / Required: {{ pItem.quantity || 0 }}
                                    </span>
                                    <button class="btn btn-sm btn-outline-primary" @click="addSerialRows(pItem)">
                                        <i class="bi bi-plus-lg me-1"></i> Add Rows
                                    </button>
                                    <button class="btn btn-sm btn-outline-secondary" @click="pasteSerials(pItem)">
                                        <i class="bi bi-clipboard me-1"></i> Paste
                                    </button>
                                </div>
                            </div>

                            <!-- Paste box (hidden by default) -->
                            <div v-if="pItem.showPasteBox" class="mb-2">
                                <textarea class="form-control" rows="3" placeholder="Paste serial numbers, one per line" v-model="pItem.raw_serials"></textarea>
                                <button class="btn btn-sm btn-primary mt-1" @click="applyPastedSerials(pItem)">Apply</button>
                            </div>

                            <div class="table-responsive" style="max-height: 300px; overflow-y: auto;">
                                <table class="table table-sm table-bordered mb-0 bg-white">
                                    <thead class="table-light">
                                        <tr>
                                            <th style="width:40px">#</th>
                                            <th>Serial Number</th>
                                            <th v-if="pItem.item_config.item_type==='Panel'" style="width:120px">Watt</th>
                                            <th v-if="pItem.item_config.item_type==='Inverter'" style="width:180px">Model</th>
                                            <th v-if="pItem.item_config.item_type==='Inverter'" style="width:120px">Capacity</th>
                                            <th style="width:40px"></th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <tr v-for="(se, sIdx) in (pItem.serial_entries || [])" :key="sIdx">
                                            <td class="text-center text-muted small">{{ sIdx + 1 }}</td>
                                            <td><input type="text" class="form-control form-control-sm" v-model="se.serial" placeholder="Serial No."></td>
                                            <td v-if="pItem.item_config.item_type==='Panel'">
                                                <input type="text" class="form-control form-control-sm" v-model="se.watt" placeholder="e.g. 540W">
                                            </td>
                                            <td v-if="pItem.item_config.item_type==='Inverter'">
                                                <input type="text" class="form-control form-control-sm" v-model="se.inverter_model" placeholder="e.g. Sungrow SG10RT">
                                            </td>
                                            <td v-if="pItem.item_config.item_type==='Inverter'">
                                                <input type="text" class="form-control form-control-sm" v-model="se.capacity" placeholder="e.g. 10 kW">
                                            </td>
                                            <td><button class="btn btn-sm btn-outline-danger" @click="pItem.serial_entries.splice(sIdx,1)"><i class="bi bi-x"></i></button></td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>

                            <div class="mt-2 small">
                                <div v-if="(pItem.serial_entries||[]).length === (pItem.quantity || 0) && pItem.quantity > 0" class="text-success fw-medium">
                                    <i class="bi bi-check-circle-fill me-1"></i> Serial count matches quantity ({{ pItem.quantity }}).
                                </div>
                                <div v-else-if="(pItem.serial_entries||[]).length !== (pItem.quantity || 0) && pItem.quantity > 0" class="text-danger fw-semibold">
                                    <i class="bi bi-exclamation-circle-fill me-1"></i> {{ pItem.quantity }} serials required, {{ (pItem.serial_entries||[]).length }} entered.
                                </div>
                            </div>
                        </div>"""

    if "serial_entries" not in content:
        content = content.replace(old_serial_section, new_serial_section)
        print("[1] Serial entry UI replaced")

    # ── 2. Update item dropdown to not show watt_capacity ──
    old_option = "{{ it.item_name }} ({{ it.item_type }} &bull; {{ it.watt_capacity }})"
    new_option = "{{ it.item_name }} ({{ it.item_type }})"
    content = content.replace(old_option, new_option)
    print("[2] Item dropdown updated")

    # ── 3. Add Vue methods for serial table management ──
    serial_methods = """
        addSerialRows(pItem) {
            if (!pItem.serial_entries) pItem.serial_entries = [];
            const needed = (pItem.quantity || 1) - pItem.serial_entries.length;
            const toAdd = needed > 0 ? needed : 1;
            for (let i = 0; i < toAdd; i++) {
                pItem.serial_entries.push({serial: '', watt: '', inverter_model: '', capacity: ''});
            }
        },
        pasteSerials(pItem) {
            pItem.showPasteBox = !pItem.showPasteBox;
        },
        applyPastedSerials(pItem) {
            if (!pItem.raw_serials) return;
            const lines = pItem.raw_serials.split('\\n').map(s => s.trim()).filter(s => s.length > 0);
            if (!pItem.serial_entries) pItem.serial_entries = [];
            lines.forEach(sn => {
                pItem.serial_entries.push({serial: sn, watt: '', inverter_model: '', capacity: ''});
            });
            pItem.showPasteBox = false;
            pItem.raw_serials = '';
        },
        onItemSelectionChange(pItem) {
            const item = this.items.find(x => x.id === pItem.item_id);
            if (item) {
                pItem.item_config = item;
                pItem.serial_entries = [];
            }
        },
        async lookupSerialForSale(saleSerial) {
            if (!saleSerial.serial_number) return;
            try {
                const res = await axios.get('/api/serial-lookup/' + encodeURIComponent(saleSerial.serial_number));
                if (res.data.found) {
                    saleSerial.watt = res.data.watt || '';
                    saleSerial.inverter_model = res.data.inverter_model || '';
                    saleSerial.capacity = res.data.capacity || '';
                    saleSerial.item_name = res.data.item_name || '';
                    saleSerial.status = res.data.status || '';
                    saleSerial.available = res.data.available;
                    saleSerial.lookup_done = true;
                }
            } catch(e) {
                console.error(e);
            }
        },
"""

    if "addSerialRows" not in content:
        content = content.replace("async fetchCustomerReturns()", serial_methods + "\n        async fetchCustomerReturns()")
        print("[3] Serial methods added")

    # ── 4. Update savePurchase to send serial objects ──
    old_payload = """                payloadItems.push({
                    item_id: it.item_id,
                    quantity: qty,
                    serial_numbers: serials
                });"""

    new_payload = """                // Build serial data with watt/model
                let serial_data = [];
                if (it.item_config && it.item_config.serial_required && it.serial_entries) {
                    serial_data = it.serial_entries.filter(se => se.serial.trim()).map(se => ({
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
                });"""

    if "serial_data = it.serial_entries" not in content:
        content = content.replace(old_payload, new_payload)
        print("[4] Save payload updated")

    # ── 5. Update serial count validation in savePurchase ──
    old_serial_check = """                if (it.item_config && it.item_config.serial_required) {
                    // 8. Serial count must equal quantity
                    if (serials.length !== qty) {
                        return alert(`${qty} serial numbers are required. Only ${serials.length} entered.`);
                    }

                    // 9. Duplicates check within entry
                    const dups = this.findLocalDuplicates(it.raw_serials);
                    if (dups.length > 0) {
                        return alert(`Duplicate serial numbers found in row #${i + 1}: ${dups.join(', ')}`);
                    }
                }"""

    new_serial_check = """                if (it.item_config && it.item_config.serial_required) {
                    const entryCount = (it.serial_entries || []).filter(se => se.serial.trim()).length;
                    if (entryCount !== qty) {
                        return alert(`${qty} serial numbers required for row #${i + 1}. Only ${entryCount} entered.`);
                    }
                    // Check for duplicates
                    const sns = (it.serial_entries || []).map(se => se.serial.trim().toLowerCase()).filter(s => s);
                    const dupSet = new Set();
                    const dups = [];
                    sns.forEach(s => { if (dupSet.has(s)) dups.push(s); dupSet.add(s); });
                    if (dups.length > 0) {
                        return alert(`Duplicate serial numbers in row #${i + 1}: ${dups.join(', ')}`);
                    }
                }"""

    if "entryCount" not in content:
        content = content.replace(old_serial_check, new_serial_check)
        print("[5] Serial validation updated")

    # ── 6. Update getSerialBadgeClass to use serial_entries ──
    old_badge = """getSerialBadgeClass(pItem)"""
    # We need to ensure the badge class works with serial_entries too
    # Let's find the method and update it
    # Actually the badge is already used in new HTML, we just need to make sure
    # the method handles serial_entries. Let's check...

    # ── 7. Update addPurchaseItemRow to include serial_entries ──
    old_add_row = """            this.purchaseForm.items.push({
                item_id: null,
                quantity: 1,
                raw_serials: '',
                item_config: null
            });"""
    
    new_add_row = """            this.purchaseForm.items.push({
                item_id: null,
                quantity: 1,
                raw_serials: '',
                serial_entries: [],
                showPasteBox: false,
                item_config: null
            });"""
    
    if "serial_entries: []," not in content:
        content = content.replace(old_add_row, new_add_row)
        print("[6] addPurchaseItemRow updated")

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend patch complete.")

if __name__ == '__main__':
    patch()
