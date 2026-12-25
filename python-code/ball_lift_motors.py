#!/usr/bin/env python3
"""LiftGroup (1 Motor) und BallGroup (7 Motoren) mit A4988 am Raspberry Pi 4.

Jede Gruppe hat ihren eigenen DIR-Pin, alle Treiber teilen denselben EN-Pin.
Der Lift läuft endlos in einem eigenen Thread, die Bälle im Hauptthread.
Abbruch mit Ctrl+C.
"""
import signal
import sys
from threading import Event, Thread
from time import sleep

from gpiozero import DigitalOutputDevice
from gpiozero import OutputDevice

EN_PIN = 22                                # alle Treiber, aktiv-low

POWER_PIN = 10                             # HIGH vom Programmstart bis -ende
POWER_ON_WAIT = 2                          # Wartezeit nach dem Einschalten, s

LIFT_STEP_PINS = [18]
LIFT_DIR_PIN = 4
LIFT_SPEED = 450

BALL_STEP_PINS = [17, 23, 5, 12, 19, 16, 21]
BALL_DIR_PIN = 27
BALL_SPEED = 200
BALL_WAIT_BETWEEN = 0.85   # Pause zwischen den Ball Motoren, s

STEP_HIGH_TIME = 0.0015                    # feste High-Zeit des STEP-Pulses (s)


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


class StepperGroup:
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


def run_lift(group, stop):
    """Dreht den Lift, bis `stop` gesetzt ist."""
    try:
        while not stop.is_set():
            group.rotate(-360, speed=LIFT_SPEED)   # negativ = Richtung umgekehrt
    finally:
        stop.set()                         # Lift-Fehler stoppt auch die Bälle


def run_balls(group, stop):
    """Dreht die Ballmotoren der Reihe nach, bis `stop` gesetzt ist."""
    while not stop.is_set():
        for m in range(len(group.motors)):
            group.rotate(90, motors=[m], speed=BALL_SPEED)
            print(group.angles())
            if stop.wait(BALL_WAIT_BETWEEN):             # Pause, bei Stopp sofort beenden
                break


if __name__ == "__main__":
    # SIGTERM (kill, systemd stop) wie ein normales Programmende behandeln,
    # damit die finally-Blöcke unten laufen
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))

    # GPIO10 einschalten: bleibt dauerhaft HIGH, bis er unten im finally
    # wieder ausgeschaltet wird
    power = OutputDevice(POWER_PIN, active_high=False, initial_value=False)
    print(f" {power.pin} power is on")
    try:
        power.on()
        sleep(POWER_ON_WAIT)               # warten, bevor die Motoren anlaufen

        # EN ist aktiv-low: on() => Pin LOW => alle Treiber aktiv
        enable = DigitalOutputDevice(EN_PIN, active_high=False,
                                     initial_value=False)
        lift_group = StepperGroup(LIFT_STEP_PINS, LIFT_DIR_PIN)
        ball_group = StepperGroup(BALL_STEP_PINS, BALL_DIR_PIN)
        stop = Event()
        lift_thread = Thread(target=run_lift, args=(lift_group, stop))

        try:
            enable.on()
            sleep(0.001)
            lift_thread.start()
            run_balls(ball_group, stop)
        except KeyboardInterrupt:
            print("Aborted")
        finally:
            stop.set()
            if lift_thread.is_alive():
                lift_thread.join()         # Lift beendet seine Umdrehung
            enable.off()                   # alle Spulen stromlos
            lift_group.close()
            ball_group.close()
            enable.close()
    except KeyboardInterrupt:              # Ctrl+C während der Wartezeit
        print("Aborted")
    finally:
        power.toggle()                        # GPIO10 bei jedem Programmende aus
        print("Power off")
        power.close()
