from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: multiple faults stored - P0301, P0171, P0420
obd_message.DTC_STORED[:] = ['03', '0301', '0171', '0420']
