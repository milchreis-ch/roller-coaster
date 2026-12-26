from gpiozero import OutputDevice
from time import sleep

relais = OutputDevice(10, active_high=False, initial_value=False)
relais.on()    # Pin LOW, Relais zieht an
print("on")

input("Press Enter to continue...")

relais.toggle()
relais.close()
print("off")
