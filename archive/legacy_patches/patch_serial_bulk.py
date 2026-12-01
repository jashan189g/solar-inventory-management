"""
Fix serial entry: Make it bulk-paste friendly with proper Vue reactivity.
Step 1: Paste serials in textarea (bulk)
Step 2: Set common watt/model for all (with option to edit individual ones)
"""

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Replace the entire serial section
    old_section_start = '<!-- Serial Numbers Section for Serial-Tracked Items -->'
    old_section_end = '<!-- Non-Serial Item Note -->'
    
    start_idx = content.find(old_section_start)
    end_idx = content.find(old_section_end)
    
    if start_idx == -1 or end_idx == -1:
        print("ERROR: Could not find serial section markers")
        return

    new_section = """<!-- Serial Numbers Section for Serial-Tracked Items -->
                        <div v-if="pItem.item_config && pItem.item_config.serial_required" class="mt-3 p-3 border rounded bg-light-subtle">
                            <div class="fw-semibold small text-dark d-flex align-items-center gap-2 mb-2">
                                <i class="bi bi-upc-scan text-primary"></i>
                                <span>Serial Numbers</span>
                                <span class="badge py-1 px-2" :class="pItem.serialsParsed ? (pItem.parsedSerials.length === (pItem.quantity||0) ? 'bg-success' : 'bg-danger') : 'bg-secondary'">
                                    {{ pItem.serialsParsed ? pItem.parsedSerials.length : 0 }} / {{ pItem.quantity || 0 }}
                                </span>
                            </div>

                            <!-- STEP 1: Paste serials in bulk -->
                            <div v-if="!pItem.serialsParsed">
                                <textarea 
                                    class="form-control serial-textarea" 
                                    rows="5" 
                                    placeholder="Paste serial numbers here, one per line&#10;TATA001&#10;TATA002&#10;TATA003..."
                                    v-model="pItem.raw_serials">
                                </textarea>
                                <div class="mt-2 d-flex gap-2 align-items-center">
                                    <button class="btn btn-sm btn-primary fw-semibold" @click="parseSerials(pItem)">
                                        <i class="bi bi-check-lg me-1"></i> Parse Serials
                                    </button>
                                    <span class="text-muted small">Lines: {{ getSerialLinesCount(pItem.raw_serials) }}</span>
                                </div>
                            </div>

                            <!-- STEP 2: After parsing - show table with watt/model -->
                            <div v-if="pItem.serialsParsed">
                                <!-- Set All controls -->
                                <div class="d-flex gap-2 align-items-end mb-2 flex-wrap">
                                    <div v-if="pItem.item_config.item_type==='Panel'">
                                        <label class="form-label small fw-semibold mb-0">Set Watt for ALL</label>
                                        <div class="input-group input-group-sm" style="width:200px">
                                            <input type="text" class="form-control" v-model="pItem.bulkWatt" placeholder="e.g. 540W">
                                            <button class="btn btn-primary" @click="setAllWatt(pItem)">Apply</button>
                                        </div>
                                    </div>
                                    <div v-if="pItem.item_config.item_type==='Inverter'" class="d-flex gap-2">
                                        <div>
                                            <label class="form-label small fw-semibold mb-0">Set Model for ALL</label>
                                            <div class="input-group input-group-sm" style="width:220px">
                                                <input type="text" class="form-control" v-model="pItem.bulkModel" placeholder="e.g. Sungrow SG10RT">
                                                <button class="btn btn-primary" @click="setAllModel(pItem)">Apply</button>
                                            </div>
                                        </div>
                                        <div>
                                            <label class="form-label small fw-semibold mb-0">Set Capacity for ALL</label>
                                            <div class="input-group input-group-sm" style="width:180px">
                                                <input type="text" class="form-control" v-model="pItem.bulkCapacity" placeholder="e.g. 10 kW">
                                                <button class="btn btn-primary" @click="setAllCapacity(pItem)">Apply</button>
                                            </div>
                                        </div>
                                    </div>
                                    <button class="btn btn-sm btn-outline-secondary" @click="pItem.serialsParsed=false">
                                        <i class="bi bi-pencil me-1"></i> Edit Serials
                                    </button>
                                </div>

                                <div class="table-responsive" style="max-height:350px; overflow-y:auto;">
                                    <table class="table table-sm table-bordered mb-0 bg-white">
                                        <thead class="table-light sticky-top">
                                            <tr>
                                                <th style="width:40px">#</th>
                                                <th>Serial Number</th>
                                                <th v-if="pItem.item_config.item_type==='Panel'" style="width:130px">Watt</th>
                                                <th v-if="pItem.item_config.item_type==='Inverter'" style="width:200px">Model</th>
                                                <th v-if="pItem.item_config.item_type==='Inverter'" style="width:130px">Capacity</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <tr v-for="(ps, psIdx) in pItem.parsedSerials" :key="psIdx">
                                                <td class="text-center text-muted small">{{ psIdx + 1 }}</td>
                                                <td class="fw-semibold small">{{ ps.serial }}</td>
                                                <td v-if="pItem.item_config.item_type==='Panel'">
                                                    <input type="text" class="form-control form-control-sm" v-model="ps.watt" placeholder="540W">
                                                </td>
                                                <td v-if="pItem.item_config.item_type==='Inverter'">
                                                    <input type="text" class="form-control form-control-sm" v-model="ps.inverter_model" placeholder="Model">
                                                </td>
                                                <td v-if="pItem.item_config.item_type==='Inverter'">
                                                    <input type="text" class="form-control form-control-sm" v-model="ps.capacity" placeholder="10 kW">
                                                </td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </div>

                        """

    content = content[:start_idx] + new_section + content[end_idx:]
    print("[1] Serial section replaced")

    # ── Update Vue methods ──
    # Replace addSerialRows, pasteSerials, applyPastedSerials with parseSerials, setAllWatt, etc.
    old_methods = """        addSerialRows(pItem) {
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
        },"""

    new_methods = """        parseSerials(pItem) {
            if (!pItem.raw_serials) return;
            const lines = pItem.raw_serials.split('\\n').map(s => s.trim()).filter(s => s.length > 0);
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
        },
        onItemSelectionChange(pItem) {
            const item = this.items.find(x => x.id === pItem.item_id);
            if (item) {
                pItem.item_config = item;
                pItem.parsedSerials = [];
                pItem.serialsParsed = false;
                pItem.raw_serials = '';
            }
        },"""

    if "parseSerials(pItem)" not in content:
        content = content.replace(old_methods, new_methods)
        print("[2] Methods replaced")

    # ── Update savePurchase validation to use parsedSerials ──
    old_validation = """                if (it.item_config && it.item_config.serial_required) {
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

    new_validation = """                if (it.item_config && it.item_config.serial_required) {
                    if (!it.serialsParsed || !it.parsedSerials) {
                        return alert(`Please paste and parse serial numbers for row #${i + 1}.`);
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
                }"""

    content = content.replace(old_validation, new_validation)
    print("[3] Validation updated")

    # ── Update payload building to use parsedSerials ──
    old_payload = """                // Build serial data with watt/model
                let serial_data = [];
                if (it.item_config && it.item_config.serial_required && it.serial_entries) {
                    serial_data = it.serial_entries.filter(se => se.serial.trim()).map(se => ({
                        serial: se.serial.trim(),
                        watt: se.watt || '',
                        inverter_model: se.inverter_model || '',
                        capacity: se.capacity || ''
                    }));
                }"""

    new_payload = """                // Build serial data with watt/model
                let serial_data = [];
                if (it.item_config && it.item_config.serial_required && it.parsedSerials) {
                    serial_data = it.parsedSerials.map(se => ({
                        serial: se.serial.trim(),
                        watt: se.watt || '',
                        inverter_model: se.inverter_model || '',
                        capacity: se.capacity || ''
                    }));
                }"""

    content = content.replace(old_payload, new_payload)
    print("[4] Payload updated")

    # ── Update addPurchaseItemRow ──
    old_add = """            this.purchaseForm.items.push({
                item_id: null,
                quantity: 1,
                raw_serials: '',
                serial_entries: [],
                showPasteBox: false,
                item_config: null
            });"""

    new_add = """            this.purchaseForm.items.push({
                item_id: null,
                quantity: 1,
                raw_serials: '',
                parsedSerials: [],
                serialsParsed: false,
                bulkWatt: '',
                bulkModel: '',
                bulkCapacity: '',
                item_config: null
            });"""

    content = content.replace(old_add, new_add)
    print("[5] addPurchaseItemRow updated")

    # ── Update resetPurchaseForm default item ──
    old_reset_item = "raw_serials: '', serial_entries: [], showPasteBox: false, item_config: null"
    new_reset_item = "raw_serials: '', parsedSerials: [], serialsParsed: false, bulkWatt: '', bulkModel: '', bulkCapacity: '', item_config: null"
    if old_reset_item in content:
        content = content.replace(old_reset_item, new_reset_item)
        print("[6] resetPurchaseForm updated")

    # Also update the badge class method to work
    old_badge_check = "getSerialBadgeClass(pItem)"
    # The badge is now inline, no method needed

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend serial fix complete.")

if __name__ == '__main__':
    patch()
