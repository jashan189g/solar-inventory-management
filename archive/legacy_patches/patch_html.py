import re

with open('templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

with open('dashboard_html.txt', 'r', encoding='utf-8') as f:
    dash_html = f.read()

# Pattern to replace from <!-- =... DASHBOARD VIEW to just before ITEM MASTER VIEW
pattern = re.compile(r'<!-- ======================================================== -->\s*<!-- 1\. DASHBOARD VIEW.*?<!-- ======================================================== -->\s*<!-- 2\. ITEM MASTER VIEW -->', re.DOTALL)

def replacer(match):
    return dash_html + '\n        <!-- ======================================================== -->\n        <!-- 2. ITEM MASTER VIEW -->'

new_content = pattern.sub(replacer, content)

with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("index.html patched.")
