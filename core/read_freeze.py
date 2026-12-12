import obd

FREEZE_PIDS = [
    "DTC_RPM",
    "DTC_COOLANT_TEMP",
    "DTC_SPEED",
    "DTC_ENGINE_LOAD",
    "DTC_SHORT_FUEL_TRIM_1",
    "DTC_LONG_FUEL_TRIM_1",
    "DTC_INTAKE_TEMP",
    "DTC_THROTTLE_POS",
]


def get_freeze_frame(connection):
    """Читает снимок данных (режим 02). Возвращает список (имя, значение).
    Пропускает то, что машина не поддерживает или не ответила."""
    result = []
    if connection is None or not connection.is_connected():
        return result
    for name in FREEZE_PIDS:
        response = connection.query(getattr(obd.commands, name))
        if not response.is_null():
            result.append((name, response.value))
    return result
