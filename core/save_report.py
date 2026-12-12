import json
import os
from datetime import datetime


def _plain(value):
    """Превращает значение из машины в простые данные для JSON:
    {"value": число, "unit": "название единицы"}."""
    magnitude = getattr(value, "magnitude", value)
    unit = str(getattr(value, "units", ""))
    try:
        magnitude = float(magnitude)
    except (TypeError, ValueError):
        magnitude = str(magnitude)
    return {"value": magnitude, "unit": unit}


def save_report(stored, pending, freeze=None, vin=None, mileage=None, symptoms=None, notes=None):
    """Сохраняет данные визита в reports/ГГГГ-ММ-ДД_ЧЧ-ММ-СС/data.json
    и в базу истории db/history.db (если указан vin).
    Читаемые отчёты на нужном языке делаются из этого файла отдельно.
    Возвращает путь к папке визита."""
    project_dir = os.path.dirname(os.path.dirname(__file__))
    now = datetime.now()
    visit_dir = os.path.join(
        project_dir, "reports", now.strftime("%Y-%m-%d_%H-%M-%S")
    )
    os.makedirs(visit_dir, exist_ok=True)

    data = {
        "created": now.strftime("%Y-%m-%d %H:%M:%S"),
        "vin": vin,
        "mileage": mileage,
        "symptoms": symptoms,
        "notes": notes,
        "stored": [[code, desc] for code, desc in stored],
        "pending": [[code, desc] for code, desc in pending],
        "freeze": [
            {"key": key, **_plain(value)} for key, value in (freeze or [])
        ],
    }

    with open(os.path.join(visit_dir, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Автосохранение визита в db/history.db
    if vin:
        try:
            from db.history import add_or_update_vehicle, add_diagnostic
            vehicle_id = add_or_update_vehicle(vin=vin, mileage=mileage)
            add_diagnostic(
                vehicle_id=vehicle_id,
                stored=stored,
                pending=pending,
                freeze=data["freeze"],
                mileage=mileage,
                symptoms=symptoms,
                notes=notes,
                report_folder=visit_dir,
                created_at=data["created"],
            )
        except Exception:
            pass

    return visit_dir