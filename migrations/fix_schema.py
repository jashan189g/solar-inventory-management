import sqlite3
import os

def fix_schema(db_path):
    print(f"Fixing {db_path}...")
    db = sqlite3.connect(db_path)
    cursor = db.cursor()
    
    try:
        cursor.execute("PRAGMA writable_schema = 1;")
        
        # Get all tables referencing items_old
        cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND sql LIKE '%\"items_old\"%'")
        tables = cursor.fetchall()
        
        for name, sql in tables:
            new_sql = sql.replace('"items_old"', 'items')
            cursor.execute("UPDATE sqlite_master SET sql = ? WHERE type = 'table' AND name = ?", (new_sql, name))
            print(f"  Fixed table: {name}")
            
        cursor.execute("PRAGMA writable_schema = 0;")
        db.commit()
    except Exception as e:
        print(f"Error on {db_path}: {e}")
        db.rollback()
    
    # Reload schema cache
    db.close()
    
    # Verify
    db = sqlite3.connect(db_path)
    try:
        db.execute("PRAGMA integrity_check;")
        print("  Integrity check passed.")
    except Exception as e:
        print("  Integrity check failed:", e)
    db.close()

for root, dirs, files in os.walk('.'):
    for f in files:
        if f.endswith('.db'):
            fix_schema(os.path.join(root, f))
