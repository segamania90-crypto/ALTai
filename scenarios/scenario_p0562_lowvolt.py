from elm import obd_message
ObdMessage = obd_message.ObdMessage

# Scenario: low battery voltage - P0562 (System Voltage Low)
obd_message.DTC_STORED[:] = ['01', '0562']