from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: single fault stored - P0301 (Cylinder 1 Misfire Detected)
obd_message.DTC_STORED[:] = ['01', '0301']