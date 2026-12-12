from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: two faults stored - P0117 (Coolant Temp Sensor Low) and
# P0118 (Coolant Temp Sensor High) - simulates a faulty/flickering sensor
obd_message.DTC_STORED[:] = ['02', '0117', '0118']