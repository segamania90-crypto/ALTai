import obd

def read_dtc(connection):
    response = connection.query(obd.commands.GET_DTC)
    return response.value