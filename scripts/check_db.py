import sqlite3

conn = sqlite3.connect('dist/solar.db')
cur = conn.cursor()

tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print('Tables:', [t[0] for t in tables])

try:
    cur.execute('SELECT COUNT(*) FROM sales')
    print('Sales count:', cur.fetchone()[0])
    rows = cur.execute('SELECT * FROM sales').fetchall()
    for r in rows:
        print(r)
except Exception as e:
    print('Error:', e)

conn.close()
