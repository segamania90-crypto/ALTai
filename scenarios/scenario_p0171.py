from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: single fault stored - P0171 (System Too Lean, Bank 1)
obd_message.DTC_STORED[:] = ['01', '0171']
