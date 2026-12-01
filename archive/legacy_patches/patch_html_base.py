import re

def patch_html():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Print CSS
    print_css = """
    <style>
        @media print {
            body { font-size: 12px; background: #fff !important; margin: 0; padding: 0; }
            .sidebar, .nav-menu, .sidebar-footer, .topbar, .no-print, .dropdown, .toast-banner, .modal, .btn { display: none !important; }
            .main-wrapper { margin-left: 0 !important; padding: 0 !important; }
            .app-card { border: none !important; box-shadow: none !important; margin-bottom: 20px !important; }
            .app-card-header { background: #fff !important; border-bottom: 2px solid #000 !important; padding: 10px 0 !important; }
            table { width: 100% !important; border-collapse: collapse !important; margin-bottom: 20px !important; page-break-inside: auto; }
            tr { page-break-inside: avoid; page-break-after: auto; }
            th, td { border: 1px solid #000 !important; padding: 6px !important; color: #000 !important; }
            th { background-color: #f8f9fa !important; font-weight: bold !important; -webkit-print-color-adjust: exact; color-adjust: exact; }
            .badge { border: none !important; color: #000 !important; background: transparent !important; padding: 0 !important; font-weight: normal !important; }
            
            /* Print specific headers */
            .print-only-header { display: block !important; text-align: center; margin-bottom: 20px; border-bottom: 2px solid #000; padding-bottom: 10px; }
            .print-only-header h2 { margin: 0 0 5px 0; font-size: 20px; font-weight: bold; }
            .print-only-header p { margin: 0; font-size: 12px; }
            
            @page { margin: 1cm; size: A4 landscape; }
        }
        .print-only-header { display: none; }
    </style>
    """
    content = content.replace("</head>", print_css + "\n</head>")

    # 2. Add login view and update sidebar
    login_html = """
        <!-- ======================================================== -->
        <!-- LOGIN / SELECT COMPANY VIEW -->
        <!-- ======================================================== -->
        <div v-if="currentView === 'login'" class="d-flex align-items-center justify-content-center" style="height: 100vh; background: #f8f9fa; margin-left: -280px; position: relative; z-index: 1050; width: 100vw;">
            <div class="card shadow-lg border-0" style="width: 450px; max-width: 90%;">
                <div class="card-body p-5 text-center">
                    <div class="mb-4 text-primary">
                        <i class="bi bi-sun-fill" style="font-size: 3rem;"></i>
                    </div>
                    <h3 class="fw-bold mb-1">Solar Inventory</h3>
                    <p class="text-secondary mb-4">Select Company or Restore Backup to Begin</p>
                    
                    <button class="btn btn-primary w-100 py-3 mb-3 fw-bold fs-5" @click="navigate('dashboard')">
                        <i class="bi bi-box-arrow-in-right me-2"></i> Enter Solar Inventory
                    </button>
                    
                    <div class="position-relative mb-4 mt-4">
                        <hr class="text-secondary">
                        <span class="position-absolute top-50 start-50 translate-middle bg-white px-3 text-secondary small fw-bold">OR</span>
                    </div>

                    <button class="btn btn-outline-success w-100 py-2 fw-semibold" @click="$refs.restoreFileInput.click()">
                        <i class="bi bi-cloud-arrow-up-fill me-2"></i> Restore Data (Switch Company)
                    </button>
                </div>
            </div>
        </div>
    """
    
    # Hide sidebar if currentView is 'login'
    content = content.replace('class="sidebar"', 'class="sidebar" v-show="currentView !== \'login\'"')
    content = content.replace('class="main-wrapper"', 'class="main-wrapper" :style="{ marginLeft: currentView === \'login\' ? \'0\' : \'280px\' }"')
    
    content = content.replace("<!-- ======================================================== -->", login_html + "\n        <!-- ======================================================== -->", 1)
    
    # Modify exitApp to navigate to login instead of killing
    content = content.replace("async exitApp() {", "exitApp() { this.navigate('login'); },\n        async _old_exitApp() {")
    content = content.replace("currentView: 'dashboard',", "currentView: 'login',")
    
    # 3. Update backupData to use new API
    new_backup = """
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
    """
    content = re.sub(r"backupData\(\)\s*\{[^}]+\},", new_backup, content, flags=re.MULTILINE|re.DOTALL)

    # 4. CSV Export Logic
    csv_logic = """
        exportTableToCSV(tableId, filename) {
            let csv = [];
            let rows = document.querySelectorAll('#' + tableId + ' tr');
            
            for (let i = 0; i < rows.length; i++) {
                let row = [], cols = rows[i].querySelectorAll('td, th');
                
                for (let j = 0; j < cols.length; j++) {
                    // avoid actions column usually the last one, wait, we can just check class
                    if (cols[j].innerText.includes('Actions') || cols[j].querySelector('.dropdown') || cols[j].querySelector('.d-flex.gap-1')) continue;
                    let data = cols[j].innerText.replace(/(\\r\\n|\\n|\\r)/gm, ' ').trim();
                    data = data.replace(/"/g, '""');
                    row.push('"' + data + '"');
                }
                if (row.length > 0) csv.push(row.join(','));
            }

            let csvFile = new Blob([csv.join('\\n')], {type: 'text/csv'});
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
    """
    content = content.replace("backupData() {", csv_logic + "\n        backupData() {")

    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Base HTML patched successfully.")

if __name__ == '__main__':
    patch_html()
