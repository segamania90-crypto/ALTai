import obd

# Connect to the emulator (same settings as in connect.py)
connection = obd.OBD("socket://127.0.0.1:35000", baudrate=38400)

# Sort by command bytes so the output order is stable between runs
for cmd in sorted(connection.supported_commands, key=lambda c: c.command):
    print(cmd.command, cmd.name)

print("Total:", len(connection.supported_commands))

# Direct check: is RPM in the set of supported commands?
print("RPM supported:", obd.commands.RPM in connection.supported_commands)