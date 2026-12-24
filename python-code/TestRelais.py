from gpiozero import OutputDevice
from time import sleep

relais = OutputDevice(4, active_high=False, initial_value=False)
relais.on()    # Pin LOW, Relais zieht an
sleep(4)
relais.off()