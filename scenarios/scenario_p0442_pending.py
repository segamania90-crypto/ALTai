from elm import obd_message
ObdMessage = obd_message.ObdMessage

# Scenario: one pending fault - P0442 (Evaporative Emission System
# Leak Detected, Small Leak)
obd_message.DTC_PENDING[:] = ['03', '0442', '0455', '0128']