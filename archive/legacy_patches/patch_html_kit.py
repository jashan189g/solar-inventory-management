import re

with open('templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update Kit Stock Table Layout in Dashboard
kit_stock_old = """                                    <thead class="table-light">
                                        <tr>
                                            <th class="ps-3">Kit Capacity</th>
                                            <th class="text-end pe-3">Available Kits</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <tr v-for="k in stats.kit_stock" :key="k.capacity">
                                            <td class="ps-3 fw-semibold">{{ k.capacity }}</td>
                                            <td class="text-end pe-3 fw-bold text-primary fs-6">{{ k.available }}</td>
                                        </tr>"""

kit_stock_new = """                                    <thead class="table-light">
                                        <tr>
                                            <th class="ps-3">Capacity</th>
                                            <th class="text-center">Available Inverters</th>
                                            <th class="text-end pe-3">Available Kits</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <tr v-for="k in stats.kit_stock" :key="k.capacity">
                                            <td class="ps-3 fw-semibold">{{ k.capacity }}</td>
                                            <td class="text-center fw-bold">{{ k.available }}</td>
                                            <td class="text-end pe-3 fw-bold text-primary fs-6">{{ k.available }}</td>
                                        </tr>"""

content = content.replace(kit_stock_old, kit_stock_new)

# 2. Remove Kit from Item Filter dropdown
kit_filter_old = """                            <option value="Inverter">Inverters Only</option>
                            <option value="Kit">Kits Only</option>"""
kit_filter_new = """                            <option value="Inverter">Inverters Only</option>"""
content = content.replace(kit_filter_old, kit_filter_new)

# 3. Remove Kit from Item Type Modal dropdown
kit_type_old = """                            <option value="Inverter">Inverter</option>
                            <option value="Kit">Kit</option>"""
kit_type_new = """                            <option value="Inverter">Inverter</option>"""
content = content.replace(kit_type_old, kit_type_new)

# 4. Remove Kit from Sale Detail item type badge formatting (if exists)
# `(it.item_type === 'Kit' ? 'bg-info-subtle text-info' : 'badge-type-inverter')`
content = content.replace(
    """<span class="badge" :class="it.item_type === 'Panel' ? 'badge-type-panel' : (it.item_type === 'Kit' ? 'bg-info-subtle text-info' : 'badge-type-inverter')">""",
    """<span class="badge" :class="it.item_type === 'Panel' ? 'badge-type-panel' : 'badge-type-inverter'">"""
)

with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("index.html patched to remove Kit references.")
