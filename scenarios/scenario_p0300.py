from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: single fault stored - P0300 (Random/Multiple Cylinder Misfire Detected)
obd_message.DTC_STORED[:] = ['01', '0300']
