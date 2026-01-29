# From fibre2chip2fibre_edgeCoupling_V2.0.py, I find that powermeter.power[0] takes about 0.01 sec to run. I 
# think the ThorlabsPM100x library handles the pauses, so you will not end up querrying faster 
# than the sensor can handle.

import time

from pyThorlabsPM100x.driver import ThorlabsPM100x

print("hi")
powermeter = ThorlabsPM100x()
try:
    print("try")
    available_devices = powermeter.list_devices()
    time.sleep(3)
    print(available_devices)
    powermeter.connect_device(device_addr = available_devices[0][0])
    time.sleep(3)
    while True:
        userInput = input("User Input: ")
        if userInput == "break":
            break
        else:
            print(powermeter.power)
            time.sleep(3)
finally:
    powermeter.disconnect_device()
    time.sleep(3)
    print('bye reals')