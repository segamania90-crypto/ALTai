import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "codes.db")


def get_code_info(code, lang="en"):
    """Возвращает (code, description, category, severity, can_drive, source)
    или None, если кода нет. Описание берётся на языке lang (ru/es);
    если перевода нет, остаётся английское."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT code, description, category, severity, can_drive, source, "
        "description_ru, description_es FROM dtc_codes WHERE code = ?",
        (code,),
    )
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    code, description, category, severity, can_drive, source, desc_ru, desc_es = row
    translated = {"ru": desc_ru, "es": desc_es}.get(lang)
    return (code, translated or description, category, severity, can_drive, source)


if __name__ == "__main__":
    for lang in ("en", "ru", "es"):
        print(lang, get_code_info("P0301", lang))
    print(get_code_info("P9999"))  # несуществующий код: должно быть None