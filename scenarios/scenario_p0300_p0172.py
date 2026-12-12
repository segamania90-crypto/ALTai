from elm import obd_message

ObdMessage = obd_message.ObdMessage

# Scenario: two faults stored - P0300 (Random/Multiple Cylinder Misfire)
# and P0172 (System Too Rich, Bank 1) - excess fuel can cause
# misfires across multiple cylinders, not just one
obd_message.DTC_STORED[:] = ['02', '0300', '0172']