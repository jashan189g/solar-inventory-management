import os

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Inject Vue State variables
    state_injection = """
            reports: null,
            reportsLoading: false,
            reportFilter: {
                from: '',
                to: '',
                quick: 'this_month'
            },
"""
    if "reportsLoading: false," not in content:
        content = content.replace("companyList: [],", "companyList: []," + state_injection)
        print("Injected state")
    
    # 2. Add methods
    methods_injection = """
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
        async fetchReports() {
            this.reportsLoading = true;
            try {
                const params = new URLSearchParams();
                if (this.reportFilter.from) params.append('from', this.reportFilter.from);
                if (this.reportFilter.to) params.append('to', this.reportFilter.to);
                const res = await axios.get('/api/reports?' + params.toString());
                this.reports = res.data;
            } catch (err) {
                console.error(err);
                this.showToast('Failed to load reports', 'error');
            } finally {
                this.reportsLoading = false;
            }
        },
"""
    if "async fetchReports()" not in content:
        # Find the line with async fetchDashboardStats() {
        lines = content.split('\\n')
        for i, line in enumerate(lines):
            if 'async fetchDashboardStats() {' in line:
                lines.insert(i, methods_injection)
                break
        content = '\\n'.join(lines)
        print("Injected methods")

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Vue logic injected successfully.")

if __name__ == '__main__':
    patch()
