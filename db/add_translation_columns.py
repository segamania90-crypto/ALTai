import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "codes.db")
NEW_COLUMNS = ["description_ru", "description_es"]

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(dtc_codes)")
existing = [row[1] for row in cursor.fetchall()]
print("Было колонок:", existing)

for column in NEW_COLUMNS:
    if column not in existing:
        cursor.execute(f"ALTER TABLE dtc_codes ADD COLUMN {column} TEXT")
        print("Добавлена колонка:", column)
    else:
        print("Уже есть:", column)

conn.commit()

cursor.execute("PRAGMA table_info(dtc_codes)")
print("Стало колонок:", [row[1] for row in cursor.fetchall()])

cursor.execute("SELECT COUNT(*) FROM dtc_codes")
print("Кодов в базе:", cursor.fetchone()[0])

conn.close()