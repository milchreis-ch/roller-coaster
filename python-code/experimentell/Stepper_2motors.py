#!/usr/bin/env python3
"""A4988-Schrittmotoren am Raspberry Pi 4 (gpiozero).

Alle Treiber teilen DIR und EN, jeder Motor hat einen eigenen STEP-Pin.
1 Motor:   STEP_PINS = [17]
2 Motoren: STEP_PINS = [17, 23]
"""
from time import sleep

from gpiozero import DigitalOutputDevice

STEP_PINS = [17, 23]   # GPIO17 = Motor 1, GPIO23 = Motor 2
DIR_PIN = 27           # gemeinsam
EN_PIN = 22            # gemeinsam, aktiv-low


class StepperGroup:
    """Gruppe von A4988-Treibern mit gemeinsamem DIR und EN."""

    def __init__(self, step_pins, dir_pin, enable_pin,
                 steps_per_rev=200, microsteps=1):
        self.steps = [DigitalOutputDevice(p) for p in step_pins]
        self.dir = DigitalOutputDevice(dir_pin)
        # EN ist aktiv-low: on() => Pin LOW => Treiber aktiv
        self.enable = DigitalOutputDevice(enable_pin, active_high=False,
                                          initial_value=False)
        self.steps_per_rev = steps_per_rev * microsteps
        self.positions = [0] * len(self.steps)

    def on(self):
        self.enable.on()
        sleep(0.001)

    def off(self):
        """Alle Spulen stromlos (kein Haltemoment)."""
        self.enable.off()

    def rotate(self, degrees, motors=None, speed=150):
        """Dreht die gewählten Motoren gleichzeitig um `degrees`.

        motors: Liste von Indizes (0 = Motor 1), None = alle.
        speed:  Schritte pro Sekunde.
        Da DIR gemeinsam ist, drehen gleichzeitig bewegte Motoren
        immer in dieselbe Richtung.
        """
        motors = list(range(len(self.steps))) if motors is None else motors
        steps = round(degrees / 360 * self.steps_per_rev)
        self.dir.value = steps > 0
        sleep(0.00001)  # DIR-Setup-Zeit
        half = 1.0 / (2 * speed)
        for _ in range(abs(steps)):
            for m in motors:
                self.steps[m].on()
            sleep(half)
            for m in motors:
                self.steps[m].off()
            sleep(half)
        for m in motors:
            self.positions[m] += steps

    def angle(self, motor):
        return self.positions[motor] * 360 / self.steps_per_rev

    def close(self):
        self.off()
        for d in (*self.steps, self.dir, self.enable):
            d.close()


if __name__ == "__main__":
    group = StepperGroup(STEP_PINS, DIR_PIN, EN_PIN)
    try:
        group.on()
        for _ in range(4):                 # alle Motoren 4 × 90°
            group.rotate(90, speed=150)
            print([f"{group.angle(m):.0f}°" for m in range(len(STEP_PINS))])
            sleep(1)
        group.rotate(-360, speed=300)      # alle zurück zum Start
        sleep(1)
        if len(STEP_PINS) > 1:
            group.rotate(-90, motors=[0])   # nur Motor 1
            sleep(0.5)
            group.rotate(450, motors=[0])   # nur Motor 1 zurück
            sleep(0.5)
            group.rotate(90, motors=[1])   # nur Motor 2
            sleep(0.5)
            group.rotate(-450, motors=[1])  # nur Motor 2 zurück
    finally:
        group.close()
