import re

def patch_backend():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    new_endpoints = """
# ----------------- SYSTEM API -----------------

@app.route('/api/backup', methods=['GET'])
def backup_database():
    try:
        filename = f"solar_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        return send_file(DATABASE, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/restore', methods=['POST'])
def restore_database():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.db'):
        return jsonify({'success': False, 'error': 'Invalid file format. Please select a .db file.'}), 400

    try:
        # Close current db connection in request
        db = getattr(g, '_database', None)
        if db is not None:
            db.close()
            g._database = None
            
        file.save(DATABASE)
        
        # Re-init db in case schema is missing/older
        init_db()
        return jsonify({'success': True, 'message': 'Database restored successfully! The application will now reload.'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/exit', methods=['POST'])
def exit_app():
    import os
    import threading
    def shutdown():
        os._exit(0)
    threading.Timer(0.5, shutdown).start()
    return jsonify({'success': True})
"""

    start_marker = "if __name__ == '__main__':"
    idx = content.find(start_marker)
    if idx != -1:
        new_content = content[:idx] + new_endpoints + '\n' + content[idx:]
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("System API patched successfully.")
    else:
        print("Marker not found.")

if __name__ == '__main__':
    patch_backend()
