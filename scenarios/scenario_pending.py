from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: one pending fault - P0171 (System Too Lean, Bank 1)
obd_message.DTC_PENDING[:] = ['01', '0171']