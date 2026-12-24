from gpiozero import LED
from time import sleep

print("Start")

# gnd = LED(9)
# gnd.on()

def testLed(pin, tries):
    try:
        led = LED(pin)
    except ValueError as ve:
        print("invalid pin" + str(pin) + "; ValueError: " + str(ve))
    except UnboundLocalError as ue:
        print("invalid pin" + str(pin) + "; UnboundLocalError: " + str(e))
    else:
        zaehler = 0
        while zaehler < tries:
            print("turn pin " + str(pin) + " on" + str(zaehler))
            led.on()
            sleep(30)
            led.off()
            print("turn pin " + str(pin) + " off" + str(zaehler))
            zaehler += 1

for pin in range(17, 18, 1):
    testLed(pin, 1)

# gnd.off()
print("Fertig")
