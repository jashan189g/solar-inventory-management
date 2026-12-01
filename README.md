# ☀️ Solar Inventory Management System

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-green.svg)](https://flask.palletsprojects.com/)
[![pywebview](https://img.shields.io/badge/pywebview-5.0%2B-orange.svg)](https://pywebview.flowrl.com/)
[![Vue.js](https://img.shields.io/badge/Vue.js-3.0-4FC08D.svg)](https://vuejs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A dedicated, offline-first desktop inventory management software tailored for **Solar Panel & Inverter Distributors, EPC Contractors, and Renewable Energy Dealers**.

Built with a **Python/Flask** backend and a responsive **Vue 3** Single Page Application bundled inside a native Windows desktop window via **pywebview** and **PyInstaller**.

---

## 🚀 Key Features

- **Multi-Company Management**: Manage multiple legal entities, branch offices, or client projects with isolated SQLite databases.
- **Solar-Specific Item Catalog**:
  - Differentiate between **Panels** and **Inverters**.
  - Track **Watt Capacity** (e.g., 540W, 550W, 580W, 600W Bi-facial) and **DCR vs. Non-DCR** compliances.
- **Inward Purchases & Opening Stock**:
  - Record supplier consignments, vehicle numbers, invoice references, and freight costs.
  - Dedicated **Opening Stock Entry** mode to onboard existing warehouse inventory smoothly.
- **Unit-Level Serial Number Tracking**:
  - Bulk barcode serial paste / scan support.
  - Real-time stock status (In Stock, Dispatched, Damaged, Replaced).
  - Serial search lookup tool with full transaction history audit.
- **Sales & Dispatch Management**:
  - Outward delivery challans and invoices.
  - Automatic reconciliation between sold serial numbers and purchased stock.
- **Warranty, Returns & RMA**:
  - Customer Returns tracking.
  - Stock Damage logs.
  - Supplier Warranty Replacements.
- **Offline & Standalone**:
  - Zero cloud dependencies required. Works 100% offline.
  - Single-click automated database backup (`.db` export & restore).

---

## 📸 Screenshots

*(Add screenshots of your Dashboard, Serial Breakdown, and Purchase Entry screens here before sharing publicly)*

```
[ Dashboard & Stock Overview ]      [ Inward Consignment Entry ]
[ Serial Number Barcode Lookup ]    [ Multi-Company Selector ]
```

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend & API** | Python 3.10+, Flask 3.0+ |
| **Desktop Wrapper** | pywebview (Edge Chromium / WebKit) |
| **Frontend UI** | Vue 3 (Options API), Bootstrap 5.3, Bootstrap Icons, Axios |
| **Database** | SQLite3 (relational schema, foreign keys, multi-database routing) |
| **Build & Packaging** | PyInstaller 6.0+ |

---

## 📦 Installation & Setup

### Prerequisites
- Windows 10 or 11
- Python 3.10 or higher installed with `PATH` configured ([python.org](https://www.python.org/downloads/))

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/solar-inventory.git
cd solar-inventory
```

### 2. Create and Activate Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## ▶️ Running the Application

### Option A: Standard Desktop App (Native Window)
Simply double-click `run.bat` or run:
```bash
python app.py
```
This launches the application in an isolated, borderless native desktop window.

### Option B: Web Browser Mode
If you want to run it as a local web server and open it in your browser (e.g. Chrome, Edge, Firefox):
```bash
python app.py --browser
```
Or specify a custom port:
```bash
python app.py --browser --port 8080
```
Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your web browser.

---

## 🔨 Packaging as a Standalone Windows .exe

To generate a standalone `SolarInventory.exe` (runs on any Windows machine without Python installed):

1. Ensure dependencies are installed:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the build script:
   ```cmd
   build_exe.bat
   ```
3. Once completed, your executable is located in:
   ```
   dist\SolarInventory.exe
   ```

---

## 📂 Project Organization

```
solar_inventory/
├── app.py                      # Main application entry point & API backend
├── icon.ico                    # Desktop application icon
├── requirements.txt            # Python dependencies
├── run.bat                     # Windows one-click launcher
├── build_exe.bat               # PyInstaller packaging script
├── SolarInventory.spec         # PyInstaller specification
├── .gitignore                  # Git exclusions (caches, local DBs, secrets)
├── .env.example                # Sample environment configuration
├── README.md                   # Project documentation
├── ARCHITECTURE.md             # Technical architecture & schema guide
├── templates/                  # Frontend single-page application
│   ├── index.html              # Vue 3 reactive UI & CSS
│   └── logo.png                # Branding assets
├── migrations/                 # SQLite database schema migration utilities
├── scripts/                    # Developer tools & database inspection helpers
├── tests/                      # Automated functional & E2E tests
└── archive/                    # Archived AI development scratch & historical patches
```

---

## 🔒 Security & Privacy

- **Data Privacy**: Local operational databases (`*.db`, `companies/`), backup zip files, and sensitive credentials are strictly excluded via `.gitignore`.
- **First Launch**: When launching with a fresh setup, the application automatically initializes an empty SQLite schema via `init_db()` and creates a fresh company registry.

---

## 💡 Troubleshooting

- **pywebview fails to start**: If you are on an older Windows 10 installation without WebView2, the application automatically catches the exception and falls back to opening in your default web browser. You can install Microsoft WebView2 Runtime from [Microsoft Edge WebView2](https://developer.microsoft.com/en-us/microsoft-edge/webview2/).
- **Port already in use**: If port 5000 is occupied, pass `--port 5050` when launching.

---

## ⚠️ Limitations & Roadmap

- Current release is tailored for Windows desktop environments.
- Cloud synchronization and multi-user concurrent networking can be enabled by mounting the SQLite database onto a managed PostgreSQL or remote MySQL instance in future releases.

---

## 📄 License
This project is licensed under the [MIT License](LICENSE) - see the LICENSE file for details.
