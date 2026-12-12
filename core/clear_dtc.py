import obd


def clear_dtc(connection):
    """Стирает коды ошибок (режим 04). Возвращает True при успехе."""
    if connection is None or not connection.is_connected():
        return False
    response = connection.query(obd.commands.CLEAR_DTC)
    return len(response.messages) > 0