import re

def patch_backend():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    new_endpoints = """
@app.route('/api/backup_local', methods=['POST'])
def backup_local():
    import tkinter as tk
    from tkinter import filedialog
    import shutil
    import threading
    
    result = {'path': None, 'error': None}
    def ask():
        try:
            root = tk.Tk()
            root.attributes("-topmost", True)
            root.withdraw()
            file_path = filedialog.asksaveasfilename(
                parent=root,
                defaultextension=".db",
                initialfile=f"solar_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db",
                title="Save Backup As",
                filetypes=[("Database Files", "*.db")]
            )
            root.destroy()
            if file_path:
                shutil.copy2(DATABASE, file_path)
                result['path'] = file_path
        except Exception as e:
            result['error'] = str(e)

    t = threading.Thread(target=ask)
    t.start()
    t.join()
    
    if result['error']:
        return jsonify({'success': False, 'error': result['error']}), 500
    if result['path']:
        return jsonify({'success': True, 'message': f"Backup saved successfully to {result['path']}"})
    return jsonify({'success': False, 'error': 'Backup cancelled.'})
"""

    start_marker = "@app.route('/api/restore', methods=['POST'])"
    idx = content.find(start_marker)
    if idx != -1:
        new_content = content[:idx] + new_endpoints + '\n' + content[idx:]
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("Backend backup dialog patched successfully.")
    else:
        print("Marker not found.")

if __name__ == '__main__':
    patch_backend()
