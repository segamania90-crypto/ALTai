import obd


def get_air_data(connection):
    """Returns (intake pressure MAP, air flow MAF, throttle position).
    If there is no answer for a parameter, None is in its place."""
    results = []
    for cmd in (obd.commands.INTAKE_PRESSURE, obd.commands.MAF, obd.commands.THROTTLE_POS):
        response = connection.query(cmd)
        results.append(None if response.is_null() else response.value)
    return tuple(results)
