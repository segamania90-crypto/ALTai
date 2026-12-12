from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: single fault stored - P0118 (Engine Coolant Temperature Sensor Circuit High)
obd_message.DTC_STORED[:] = ['01', '0118']
