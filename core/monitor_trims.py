import obd


def get_fuel_trims(connection):
    """Возвращает (краткосрочная, долгосрочная) топливные коррекции банка 1.
    Если на параметр нет ответа, на его месте None."""
    results = []
    for cmd in (obd.commands.SHORT_FUEL_TRIM_1, obd.commands.LONG_FUEL_TRIM_1):
        response = connection.query(cmd)
        results.append(None if response.is_null() else response.value)
    return tuple(results)
