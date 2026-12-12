from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario 1: healthy car, no faults stored
obd_message.DTC_STORED[:] = []