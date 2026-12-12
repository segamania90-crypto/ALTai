from elm import obd_message
ObdMessage = obd_message.ObdMessage

# Scenario: engine overheat - P0217 (Engine Over Temperature Condition)
obd_message.DTC_STORED[:] = ['01', '0217']