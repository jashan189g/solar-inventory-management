import sqlite3
import os
import glob

def migrate_db(db_path):
    print(f"Migrating {db_path}...")
    db = sqlite3.connect(db_path)
    cursor = db.cursor()

    cursor.execute("PRAGMA foreign_keys = OFF;")
    db.commit()

    try:
        cursor.execute("BEGIN TRANSACTION;")
        
        # Check if already migrated
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='items'")
        row = cursor.fetchone()
        if not row:
            print("No items table.")
            return
            
        sql = row[0]
        if 'UNIQUE(item_name, watt_capacity' in sql:
            print("Already migrated.")
            cursor.execute("ROLLBACK;")
            return

        # Rename existing table
        cursor.execute("ALTER TABLE items RENAME TO items_old;")
        
        # Create new table
        cursor.execute('''
            CREATE TABLE items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL COLLATE NOCASE,
                item_type TEXT NOT NULL CHECK(item_type IN ('Panel', 'Inverter')),
                watt_capacity TEXT DEFAULT '',
                dcr TEXT NOT NULL CHECK(dcr IN ('Yes', 'No', 'Not Applicable')),
                serial_required INTEGER NOT NULL DEFAULT 1 CHECK(serial_required IN (0, 1)),
                status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive')),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(item_name, watt_capacity COLLATE NOCASE)
            );
        ''')
        
        # Copy data
        cursor.execute('''
            INSERT INTO items (id, item_name, item_type, watt_capacity, dcr, serial_required, status, created_at)
            SELECT id, item_name, item_type, watt_capacity, dcr, serial_required, status, created_at
            FROM items_old;
        ''')
        
        # Drop old table
        cursor.execute("DROP TABLE items_old;")
        
        cursor.execute("COMMIT;")
        print(f"Migration successful for {db_path}.")
    except Exception as e:
        cursor.execute("ROLLBACK;")
        print(f"Migration failed for {db_path}: {e}")

    cursor.execute("PRAGMA foreign_keys = ON;")
    db.commit()
    db.close()

if __name__ == '__main__':
    # Find all .db files in the project
    for root, dirs, files in os.walk('.'):
        for f in files:
            if f.endswith('.db'):
                migrate_db(os.path.join(root, f))
