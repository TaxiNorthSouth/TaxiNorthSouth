import sqlite3

db_path = "/opt/taxi/web/taxi.db"
try:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(drivers);")
    rows = cur.fetchall()
    print("--- Поля таблицы drivers ---")
    for r in rows:
        # r[1] - имя колонки, r[2] - тип
        print(f" - {r[1]} ({r[2]})")
    conn.close()
except Exception as e:
    print("Ошибка:", e)
