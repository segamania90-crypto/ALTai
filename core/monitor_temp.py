import obd

def get_coolant_temp(connection):
    response = connection.query(obd.commands.COOLANT_TEMP)
    return response.value