import obd


def vin_from_data(data):
    """Собирает VIN из данных ответа (режим 09, PID 02).
    Первые 3 байта (49 02 01) служебные, дальше идёт сам VIN.
    Своя расшифровка: python-OBD обрезает нули по краям VIN."""
    raw = bytes(data)[3:]
    text = raw.decode("ascii", errors="ignore")
    vin = "".join(ch for ch in text if ch.isalnum()).upper()
    return vin or None


def get_vin(connection):
    """Читает VIN (режим 09). Возвращает строку или None, если машина не ответила."""
    if connection is None or not connection.is_connected():
        return None
    response = connection.query(obd.commands.VIN)
    if not response.messages:
        return None
    return vin_from_data(response.messages[0].data)