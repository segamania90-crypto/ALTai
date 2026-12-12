import obd

def get_rpm(connection):
    response = connection.query(obd.commands.RPM)
    return response.value