import sqlite3
import os
import obd

DB_PATH = os.path.join(os.path.dirname(__file__), "codes.db")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS dtc_codes (
        code TEXT PRIMARY KEY,
        description TEXT,
        category TEXT,
        severity INTEGER,
        can_drive TEXT,
        source TEXT
    )
""")


category_map = {
    "P": "Engine/Transmission",
    "C": "Chassis",
    "B": "Body",
    "U": "Network",
}

for code, description in obd.codes.DTC.items():
    category = category_map.get(code[0], "Unknown")
    cursor.execute("""
        INSERT OR IGNORE INTO dtc_codes (code, description, category, severity, can_drive, source)
        VALUES (?, ?, ?, NULL, NULL, ?)
    """, (code, description, category, "python-OBD"))

conn.commit()
conn.close()

print("Done")