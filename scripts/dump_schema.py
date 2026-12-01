import sqlite3
c = sqlite3.connect('solar.db')
print(c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='items'").fetchone()[0])
