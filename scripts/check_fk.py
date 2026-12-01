import sqlite3
import os

for db_path in ['dist/companies/b50673a3.db', 'dist/solar.db', 'solar.db']:
    c = sqlite3.connect(db_path)
    print(f"--- {db_path} ---")
    for r in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall():
        if 'items_old' in (r[1] or ''):
            print(f"Table {r[0]} references items_old!")
            print(r[1])
