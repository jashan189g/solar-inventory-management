import sqlite3
import os

db_path = 'dist/companies/b50673a3.db'
c = sqlite3.connect(db_path)
for r in c.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger'").fetchall():
    print("TRIGGER:", r[0])
    print(r[1])
    print("---")
