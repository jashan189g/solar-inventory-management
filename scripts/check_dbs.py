import sqlite3

for db_path in ['solar.db', 'dist/solar.db']:
    try:
        c = sqlite3.connect(db_path)
        schema = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='items'").fetchone()[0]
        items = c.execute("SELECT id, item_name, watt_capacity FROM items").fetchall()
        print(f"--- {db_path} ---")
        print("Schema:", schema)
        print("Items:", items)
    except Exception as e:
        print(f"Error on {db_path}: {e}")
