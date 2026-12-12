import obd

def get_voltage(connection):
    response = connection.query(obd.commands.CONTROL_MODULE_VOLTAGE)
    return response.value
