from gpiozero import LED
from time import sleep

pin=10
red = LED(pin)

while True:
    red.on()
    print("turn pin " + str(pin) + " on")
    sleep(2)
    red.off()
    print("turn pin " + str(pin) + " off")
    sleep(2)
