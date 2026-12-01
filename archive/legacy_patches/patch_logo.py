"""Patch logo into HTML and update app.py window title + icon."""
import re

# --- Load base64 logo ---
b64 = open('logo_b64.txt').read().strip()
img_tag = f'<img src="data:image/png;base64,{b64}" style="width:40px;height:40px;border-radius:8px;" alt="Logo">'
img_tag_small = f'<img src="data:image/png;base64,{b64}" style="width:36px;height:36px;border-radius:6px;box-shadow:0 2px 6px rgba(0,0,0,0.18);" alt="Logo">'

# --- Patch HTML ---
html = open('templates/index.html', 'r', encoding='utf-8').read()

# 1. Sidebar brand icon — replace bi-sun-fill icon div with logo img
old_brand = '''        <div class="brand-header">
            <div class="brand-icon">
                <i class="bi bi-sun-fill"></i>
            </div>
            <div class="brand-text">
                <h5>SOLAR INVENTORY</h5>
                <small>Phase 2 &bull; Office Edition</small>
            </div>
        </div>'''

new_brand = f'''        <div class="brand-header">
            <div class="brand-icon" style="background:none;padding:0;">
                {img_tag}
            </div>
            <div class="brand-text">
                <h5>SOLAR INVENTORY</h5>
                <small>Management Suite</small>
            </div>
        </div>'''

if old_brand in html:
    html = html.replace(old_brand, new_brand)
    print('[1] Sidebar brand icon updated')
else:
    print('[1] WARN: Sidebar brand not found (exact match failed)')

# 2. Login page header icon — replace bi-sun-fill circle icon with logo
old_login_icon = '''                        <div class="bg-primary bg-opacity-10 rounded-circle d-flex align-items-center justify-content-center" style="width: 48px; height: 48px;">
                            <i class="bi bi-sun-fill text-primary fs-4"></i>
                        </div>'''
new_login_icon = f'''                        <div class="d-flex align-items-center justify-content-center" style="width: 48px; height: 48px;">
                            {img_tag_small}
                        </div>'''

if old_login_icon in html:
    html = html.replace(old_login_icon, new_login_icon)
    print('[2] Login page icon updated')
else:
    print('[2] WARN: Login icon not found')

# 3. Update title
html = html.replace(
    '<title>Solar Inventory Management - Phase 1</title>',
    '<title>Solar Inventory Management System</title>'
)
print('[3] Title updated')

open('templates/index.html', 'w', encoding='utf-8').write(html)
print('HTML saved.')

# --- Patch app.py ---
app = open('app.py', 'r', encoding='utf-8').read()

# Update window title
app = app.replace(
    "'Solar Inventory Software - Phase 1'",
    "'Solar Inventory Management System'"
)

# Add icon parameter to webview.create_window if not present
if 'icon.ico' not in app:
    app = app.replace(
        "webview.create_window(\n                'Solar Inventory Management System',",
        "webview.create_window(\n                'Solar Inventory Management System',"
    )
    # Add icon path to webview.start
    app = app.replace(
        'webview.start(',
        'webview.start(icon=os.path.join(os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__)), "icon.ico"), '
    )
    print('[4] App icon path added to webview.start')
else:
    print('[4] App icon already set')

open('app.py', 'w', encoding='utf-8').write(app)
print('app.py saved.')
print('Patch complete!')
