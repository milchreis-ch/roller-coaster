"""Treiber-Klasse für einen Schrittmotor an einem A4988 (Raspberry Pi, gpiozero)."""
from gpiozero import DigitalOutputDevice


class A4988:
    """Ein Schrittmotor an einem A4988: eigener STEP-Pin und Position."""

    def __init__(self, step_pin, steps_per_rev=200, microsteps=1):
        self.step = DigitalOutputDevice(step_pin)
        self.steps_per_rev = steps_per_rev * microsteps
        self.position = 0                  # aktuelle Position in Schritten

    def angle(self):
        return self.position * 360 / self.steps_per_rev

    def close(self):
        self.step.close()
