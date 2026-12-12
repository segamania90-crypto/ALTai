import json
import os
import shutil
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "history.db")
BACKUP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backups")


def get_connection(db_path=DB_PATH):
    """Возвращает соединение с базой данных SQLite."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=DB_PATH):
    """Инициализирует структуру таблиц vehicles и diagnostics."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vin TEXT UNIQUE,
                make TEXT,
                model TEXT,
                year INTEGER,
                engine TEXT,
                plate TEXT,
                mileage INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS diagnostics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                mileage INTEGER,
                symptoms TEXT,
                stored_codes TEXT,
                pending_codes TEXT,
                freeze_frame TEXT,
                live_data TEXT,
                notes TEXT,
                report_folder TEXT,
                FOREIGN KEY (vehicle_id) REFERENCES vehicles (id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_vehicles_vin ON vehicles (vin)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_diag_vehicle ON diagnostics (vehicle_id)"
        )
        conn.commit()


def get_vehicle_by_vin(vin, db_path=DB_PATH):
    """Ищет автомобиль по VIN. Возвращает dict или None."""
    if not vin:
        return None
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM vehicles WHERE vin = ?", (vin.strip().upper(),)
        ).fetchone()
        return dict(row) if row else None


def get_vehicle_by_id(vehicle_id, db_path=DB_PATH):
    """Возвращает автомобиль по id или None."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)
        ).fetchone()
        return dict(row) if row else None


def list_vehicles(db_path=DB_PATH):
    """Возвращает список всех зарегистрированных автомобилей, свежие первыми."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM vehicles ORDER BY updated_at DESC, id DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def add_or_update_vehicle(
    vin=None,
    make=None,
    model=None,
    year=None,
    engine=None,
    plate=None,
    mileage=None,
    vehicle_id=None,
    db_path=DB_PATH,
):
    """Создаёт новую машину или обновляет существующую. Возвращает vehicle_id."""
    init_db(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    clean_vin = vin.strip().upper() if vin else None

    with get_connection(db_path) as conn:
        # Если передан vehicle_id или найден существующий по VIN
        existing = None
        if vehicle_id:
            existing = conn.execute(
                "SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)
            ).fetchone()
        elif clean_vin:
            existing = conn.execute(
                "SELECT * FROM vehicles WHERE vin = ?", (clean_vin,)
            ).fetchone()

        if existing:
            v_id = existing["id"]
            conn.execute(
                """
                UPDATE vehicles SET
                    vin = COALESCE(?, vin),
                    make = COALESCE(?, make),
                    model = COALESCE(?, model),
                    year = COALESCE(?, year),
                    engine = COALESCE(?, engine),
                    plate = COALESCE(?, plate),
                    mileage = COALESCE(?, mileage),
                    updated_at = ?
                WHERE id = ?
                """,
                (clean_vin, make, model, year, engine, plate, mileage, now, v_id),
            )
            conn.commit()
            return v_id
        else:
            cursor = conn.execute(
                """
                INSERT INTO vehicles (vin, make, model, year, engine, plate, mileage, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (clean_vin, make, model, year, engine, plate, mileage, now, now),
            )
            conn.commit()
            return cursor.lastrowid


def add_diagnostic(
    vehicle_id,
    stored=None,
    pending=None,
    freeze=None,
    live_data=None,
    mileage=None,
    symptoms=None,
    notes=None,
    report_folder=None,
    created_at=None,
    db_path=DB_PATH,
):
    """Добавляет запись диагностики для автомобиля. Возвращает diagnostic_id."""
    init_db(db_path)
    now = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    stored_json = json.dumps(stored or [], ensure_ascii=False)
    pending_json = json.dumps(pending or [], ensure_ascii=False)
    freeze_json = json.dumps(freeze or [], ensure_ascii=False)
    live_json = json.dumps(live_data or {}, ensure_ascii=False)

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO diagnostics (
                vehicle_id, created_at, mileage, symptoms,
                stored_codes, pending_codes, freeze_frame,
                live_data, notes, report_folder
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                vehicle_id,
                now,
                mileage,
                symptoms,
                stored_json,
                pending_json,
                freeze_json,
                live_json,
                notes,
                report_folder,
            ),
        )
        if mileage:
            conn.execute(
                "UPDATE vehicles SET mileage = ?, updated_at = ? WHERE id = ?",
                (mileage, now, vehicle_id),
            )
        else:
            conn.execute(
                "UPDATE vehicles SET updated_at = ? WHERE id = ?",
                (now, vehicle_id),
            )
        conn.commit()
        return cursor.lastrowid


def get_diagnostics_for_vehicle(vehicle_id, db_path=DB_PATH):
    """Возвращает список всех диагностик для автомобиля, от самых новых к старым."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM diagnostics
            WHERE vehicle_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (vehicle_id,),
        ).fetchall()

        result = []
        for r in rows:
            d = dict(r)
            d["stored_codes"] = json.loads(d["stored_codes"] or "[]")
            d["pending_codes"] = json.loads(d["pending_codes"] or "[]")
            d["freeze_frame"] = json.loads(d["freeze_frame"] or "[]")
            d["live_data"] = json.loads(d["live_data"] or "{}")
            result.append(d)
        return result


def diff_diagnostics(old_diag, new_diag):
    """Сравнивает две диагностики (динамика 'было/стало').
    Возвращает словарь:
    - resolved: коды, которые были в old, но ушли в new (исправлены)
    - new: новые коды, которых не было в old (появились)
    - persistent: коды, которые сохранились в обоих визитах
    """
    def _extract_codes(diag):
        if not diag:
            return set()
        codes = diag.get("stored_codes", [])
        return {c[0] if isinstance(c, (list, tuple)) else str(c) for c in codes}

    old_codes = _extract_codes(old_diag)
    new_codes = _extract_codes(new_diag)

    return {
        "resolved": sorted(list(old_codes - new_codes)),
        "new": sorted(list(new_codes - old_codes)),
        "persistent": sorted(list(old_codes & new_codes)),
    }


def backup_db(db_path=DB_PATH, backup_dir=BACKUP_DIR):
    """Создаёт резервную копию базы данных history.db."""
    if not os.path.isfile(db_path):
        return None
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_file = os.path.join(backup_dir, f"history_{timestamp}.db")

    # Использование официального API SQLite для надёжного резервного копирования
    with sqlite3.connect(db_path) as src:
        with sqlite3.connect(backup_file) as dst:
            src.backup(dst)

    return backup_file
