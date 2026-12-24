#!/usr/bin/env python3
from gpiozero import DigitalOutputDevice
from time import sleep


class A4988:
    """Einfacher Treiber für A4988 + Schrittmotor."""

    def __init__(self, step_pin, dir_pin, enable_pin=None,
                 steps_per_rev=200, microsteps=1):
        self.step = DigitalOutputDevice(step_pin)
        self.dir = DigitalOutputDevice(dir_pin)
        # EN ist aktiv-low: on() => Pin LOW => Treiber aktiv
        self.enable = (DigitalOutputDevice(enable_pin, active_high=False,
                                           initial_value=False)
                       if enable_pin is not None else None)
        self.steps_per_rev = steps_per_rev * microsteps
        self.position = 0  # aktuelle Position in Schritten

    def on(self):
        if self.enable:
            self.enable.on()
            print(".")
            sleep(0.001)

    def off(self):
        """Spulen stromlos (Motor wird kühl, hält aber kein Moment)."""
        if self.enable:
            self.enable.off()

    def move_steps(self, steps, speed=200):
        """steps > 0 = eine Richtung, < 0 = andere. speed in Schritten/s."""
        self.dir.value = steps > 0
        sleep(0.00001)  # DIR-Setup-Zeit
        part = 1.0 / (2 * speed)
            
        print("move, steps: " + str(steps) + ", speed: " + str(speed) + ", part: " + str(part)) 
        for _ in range(abs(steps)):
            self.step.on()
            sleep(0.0015)
            self.step.off()
            sleep(part)
        self.position += steps

    def rotate(self, degrees, speed=200):
        self.move_steps(round(degrees / 360 * self.steps_per_rev), speed)

    def close(self):
        self.off()
        for d in (self.step, self.dir, self.enable):
            if d:
                d.close()
                print("close" + str(d))


if __name__ == "__main__":
    motor = A4988(step_pin=25, dir_pin=20, enable_pin=22)
    try:
        motor.on()
        print(motor.steps_per_rev)
        motor.rotate(degrees=360000, speed=200)
    except ValueError as ve:
        print("Error" + str(ve))
    else:
        print("No Error")
    finally:
        motor.close()
