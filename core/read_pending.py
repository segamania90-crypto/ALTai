import obd

def get_pending(connection):
    response = connection.query(obd.commands.GET_CURRENT_DTC)
    if response.is_null():
        return []
    return response.value