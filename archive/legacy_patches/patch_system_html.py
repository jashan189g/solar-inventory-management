import re

def patch_html():
    with open('templates/index.html', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Sidebar Links
    sidebar_system = """
            <!-- System -->
            <div class="nav-section-title mt-4">System</div>
            <a class="nav-link-btn" href="#" @click.prevent="backupData">
                <i class="bi bi-cloud-arrow-down-fill text-primary"></i>
                <span>Backup Data</span>
            </a>
            <a class="nav-link-btn" href="#" @click.prevent="$refs.restoreFileInput.click()">
                <i class="bi bi-cloud-arrow-up-fill text-success"></i>
                <span>Restore Data</span>
            </a>
            <input type="file" ref="restoreFileInput" style="display: none" accept=".db" @change="handleRestoreFile">
            
            <a class="nav-link-btn text-danger mt-2 bg-danger bg-opacity-10 border border-danger-subtle" href="#" @click.prevent="exitApp">
                <i class="bi bi-power"></i>
                <span class="fw-bold">Exit / Switch Company</span>
            </a>
"""
    
    # insert before <div class="sidebar-footer">
    footer_marker = """<div class="sidebar-footer">"""
    content = content.replace(footer_marker, sidebar_system + '\n        ' + footer_marker)

    # 2. Vue Methods
    methods_injection = """
        // ---------- System Operations ----------
        backupData() {
            window.location.href = '/api/backup';
            this.showToast('Backup download started. Please save the .db file safely.', 'success');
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
        async exitApp() {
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
"""
    
    # find mounted() to inject methods before or after
    method_marker = "async fetchPurchases() {"
    content = content.replace(method_marker, methods_injection + method_marker)

    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Frontend System patched successfully.")

if __name__ == '__main__':
    patch_html()
