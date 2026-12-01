import sqlite3

def migrate():
    db = sqlite3.connect('solar.db')
    cursor = db.cursor()
    cursor.execute('PRAGMA foreign_keys = OFF')
    
    # Check if Kit is already in the check constraint
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='items'")
    sql = cursor.fetchone()[0]
    if "'Kit'" in sql or '"Kit"' in sql:
        print("Already migrated.")
        return

    print("Migrating...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            item_type TEXT NOT NULL CHECK(item_type IN ('Panel', 'Inverter', 'Kit')),
            watt_capacity TEXT NOT NULL,
            dcr TEXT NOT NULL CHECK(dcr IN ('Yes', 'No', 'Not Applicable')),
            serial_required INTEGER NOT NULL DEFAULT 1 CHECK(serial_required IN (0, 1)),
            status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('INSERT INTO items_new SELECT id, item_name, item_type, watt_capacity, dcr, serial_required, status, created_at FROM items')
    cursor.execute('DROP TABLE items')
    cursor.execute('ALTER TABLE items_new RENAME TO items')
    db.commit()
    print('Migrated items table')

if __name__ == '__main__':
    migrate()
