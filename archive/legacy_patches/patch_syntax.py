import os

APP_FILE = 'templates/index.html'

def patch():
    with open(APP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # The broken JS contains literal newlines inside single/template quotes
    # Wait, template strings (`...`) DO support multi-line, but single quotes don't.
    # However, for CSV, we just want \n.
    
    # Fix the first string:
    bad_string_1 = "let csv = 'Date,Type,Party,Party Type,Item,Qty\n';"
    good_string_1 = "let csv = 'Date,Type,Party,Party Type,Item,Qty\\n';"
    
    # Fix the second string:
    bad_string_2 = 'csv += `${this.formatDateDisplay(r.date)},${r.type},"${r.party_name}","${r.party_type}","${r.item}",${r.qty}\n`;'
    good_string_2 = 'csv += `${this.formatDateDisplay(r.date)},${r.type},"${r.party_name}","${r.party_type}","${r.item}",${r.qty}\\n`;'

    content = content.replace(bad_string_1, good_string_1)
    content = content.replace(bad_string_2, good_string_2)

    with open(APP_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Syntax errors fixed")

if __name__ == '__main__':
    patch()
