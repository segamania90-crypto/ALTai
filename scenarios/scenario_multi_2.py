from elm import obd_message
ObdMessage = obd_message.ObdMessage

# Scenario: two faults stored - P0301 (Cylinder 1 Misfire Detected)
# and P0171 (System Too Lean, Bank 1)
obd_message.DTC_STORED[:] = ['02', '0301', '0171']