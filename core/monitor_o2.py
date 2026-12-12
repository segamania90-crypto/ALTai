import obd


def get_o2_data(connection):
    """Returns (O2 bank 1 sensor 2 voltage, wide-band sensor 1 voltage,
    wide-band sensor 1 current). If there is no answer for a parameter,
    None is in its place."""
    results = []
    for cmd in (obd.commands.O2_B1S2, obd.commands.O2_S1_WR_VOLTAGE, obd.commands.O2_S1_WR_CURRENT):
        response = connection.query(cmd)
        results.append(None if response.is_null() else response.value)
    return tuple(results)
