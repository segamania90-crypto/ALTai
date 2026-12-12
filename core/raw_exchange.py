import obd

# Turn on debug logging: the library will print every command it sends
# and every raw response it receives
obd.logger.setLevel(obd.logging.DEBUG)

# Connect to the emulator (same settings as in connect.py)
connection = obd.OBD("socket://127.0.0.1:35000", baudrate=38400)

# Ask for engine speed (mode 01, PID 0C)
rpm = connection.query(obd.commands.RPM)
print("RPM:", rpm.value)