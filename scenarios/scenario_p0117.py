from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: single fault stored - P0117 (Engine Coolant Temperature Sensor Circuit Low)
obd_message.DTC_STORED[:] = ['01', '0117']
