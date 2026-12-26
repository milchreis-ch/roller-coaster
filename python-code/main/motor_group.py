"""Gruppe von A4988-Schrittmotoren mit gemeinsamem DIR-Pin."""
from time import sleep

from gpiozero import DigitalOutputDevice

from a4988 import A4988

STEP_HIGH_TIME = 0.0015                    # feste High-Zeit des STEP-Pulses (s)


class MotorGroup:
    """Mehrere A4988 mit gemeinsamem DIR-Pin."""

    def __init__(self, step_pins, dir_pin, steps_per_rev=200, microsteps=1):
        self.motors = [A4988(p, steps_per_rev, microsteps) for p in step_pins]
        self.dir = DigitalOutputDevice(dir_pin)

    def rotate(self, degrees, motors=None, speed=150):
        """Dreht die gewählten Motoren gleichzeitig um `degrees`.

        motors: Liste von Indizes (0 = erster Motor), None = alle.
        speed:  bestimmt die Low-Zeit des Pulses (1 / (2 * speed) Sekunden).
                Die reale Schrittrate ist kleiner oder grösser als `speed`,
                da die High-Zeit fest ist (bei speed=200: 250 Schritte/s).
        Da DIR gemeinsam ist, drehen gleichzeitig bewegte Motoren
        immer in dieselbe Richtung.
        """
        selected = (self.motors if motors is None
                    else [self.motors[m] for m in motors])
        steps = round(degrees / 360 * selected[0].steps_per_rev)
        self.dir.value = steps > 0
        sleep(0.00001)                     # DIR-Setup-Zeit
        part = 1.0 / (2 * speed)
        for _ in range(abs(steps)):
            for motor in selected:
                motor.step.on()
            sleep(STEP_HIGH_TIME)
            for motor in selected:
                motor.step.off()
            sleep(part)
        for motor in selected:
            motor.position += steps

    def angles(self):
        return [f"{motor.angle():.0f}°" for motor in self.motors]

    def close(self):
        for motor in self.motors:
            motor.close()
        self.dir.close()
