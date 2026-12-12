from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: single fault stored - P0420 (Catalyst System Efficiency Below Threshold, Bank 1)
obd_message.DTC_STORED[:] = ['01', '0420']
