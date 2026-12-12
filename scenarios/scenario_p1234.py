from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: P1234 (not in database)
obd_message.DTC_STORED[:] = ['01', '1234']
