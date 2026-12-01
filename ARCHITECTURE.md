# System Architecture - Solar Inventory Management System

## 1. Overview
The **Solar Inventory Management System** is a lightweight, high-performance desktop application tailored for solar distributors, EPC contractors, and equipment installers. It manages inward consignments (Solar Panels, Inverters), serial number tracking (including DCR vs. Non-DCR and Wattage capacities), customer sales with barcode serial allocation, returns/replacements management, and multi-company ledger balances.

---

## 2. Technology Stack

- **Backend**: Python 3.10+ with [Flask](https://flask.palletsprojects.com/)
- **Desktop Window Wrapper**: [pywebview](https://pywebview.flowrl.com/) (native Edge Chromium / WebKit window with automatic browser fallback)
- **Frontend SPA**: Single-Page Application (SPA) using [Vue 3](https://vuejs.org/) (Composition/Options API), [Bootstrap 5](https://getbootstrap.com/), [Bootstrap Icons](https://icons.getbootstrap.com/), and [Axios](https://axios-http.com/)
- **Database**: SQLite3 with foreign keys, relational cascades, transaction rollback, and automated schema migrations
- **Packaging**: [PyInstaller](https://pyinstaller.org/) for single-file, zero-dependency Windows desktop executable (`SolarInventory.exe`)

---

## 3. Directory Layout & Module Structure

```text
solar_inventory/
├── app.py                      # Main entrypoint, Flask API routes, DB layer & GUI starter
├── icon.ico                    # Desktop window & taskbar icon
├── requirements.txt            # Python dependencies
├── run.bat                     # Windows one-click launcher
├── build_exe.bat               # Windows executable compiler script
├── SolarInventory.spec         # PyInstaller build specification
├── .gitignore                  # Git exclusions for secrets, local databases, build folders
├── .env.example                # Sample environment configuration template
├── README.md                   # Main user & developer guide
├── ARCHITECTURE.md             # This document
│
├── templates/                  # Frontend presentation layer
│   ├── index.html              # Reactive Vue 3 Single Page Application
│   └── logo.png                # Solar Inventory logo asset
│
├── migrations/                 # Schema migration & evolution scripts
│   ├── migrate.py              # Single DB migration routine
│   ├── migrate_all.py          # Batch migration across all company databases
│   └── fix_schema.py           # Integrity check & schema fix script
│
├── scripts/                    # Developer & administrative utilities
│   ├── check_db.py             # SQLite table and row counter
│   ├── check_fk.py             # Foreign key constraints auditor
│   ├── check_triggers.py       # SQLite trigger auditor
│   ├── dump_schema.py          # Database DDL exporter
│   └── make_icon.py            # Icon creation helper
│
├── tests/                      # Verification and regression test suite
│   ├── test_phase1.py          # Functional test assertions
│   └── test_e2e_scenarios.py   # Comprehensive end-to-end sales/returns workflows
│
└── archive/                    # Archived development assets
    ├── legacy_patches/         # 36 historical patch scripts (already integrated)
    ├── dev_scratch/            # Early syntax parsers and temporary JS checks
    └── legacy_snippets/        # Intermediate code fragments
```

---

## 4. Architectural Components

### 4.1 Application Entry Point (`app.py`)
`app.py` fulfills dual roles:
1. **Flask API Server**: Serves `templates/index.html` on `/` and provides a comprehensive RESTful JSON API on `/api/*`.
2. **Desktop Window Manager**: Uses `pywebview` to present the application as an isolated native desktop software without browser headers or URL bars.
3. **Execution Modes**:
   - **Default Desktop GUI Mode**: Runs embedded pywebview window with native maximize/minimize and local system trays.
   - **Browser/Server Mode**: Passing `--browser`, `--server`, or setting `SOLAR_USE_BROWSER=1` runs Flask as an HTTP server accessible via browser at `http://127.0.0.1:5000`.

### 4.2 Multi-Company Data Isolation
The application provides complete data segregation for multiple business entities:
- **Registry**: `companies_registry.json` tracks metadata (Company Name, GSTIN, Address, Contact, Last Opened).
- **Storage**: Each registered company possesses its own independent SQLite database inside `companies/<company_id>.db`.
- **Legacy Migration**: Upon first startup, any existing single-tenant `solar.db` is automatically imported as the initial active company.
- **Dynamic Context**: Switching companies via `/api/companies/<id>/open` hot-swaps the active SQLite connection handle (`g._database`).

### 4.3 Database Schema & Entities
- **`items`**: Catalog of solar panels (wattage capacity, DCR status) and solar inverters.
- **`parties`**: Unified ledger directory of Suppliers and Customers.
- **`purchases` & `purchase_items`**: Inward consignments and opening stock entries.
- **`purchase_serial_numbers`**: Unit-level tracking of inward barcodes.
- **`sales` & `sale_items`**: Outward consignments, invoices, customer billing.
- **`sale_serial_numbers`**: Serial numbers assigned to customer invoices with automatic or manual reconciliation against purchased stock.
- **`customer_returns` & `supplier_replacements`**: RMA and warranty replacement tracking.

---

## 5. Security & Privacy Guarantees
- Local data and company records (`*.db`, `companies/`, `companies_registry.json`) are strictly excluded from version control.
- Dummy templates and automated initialization (`init_db()`) handle fresh installations cleanly without exposing confidential distributor or client data.
