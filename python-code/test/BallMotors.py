#!/usr/bin/env python3
"""Test der Ball-Motoren: dreht die Motoren der Reihe nach, endlos.

Jeder Motor dreht um 90°, danach folgt eine kurze Pause.
Die Motoren brauchen Spannung: zuerst TestRelais.py in einem zweiten
Terminal starten.
Verwendet die Klasse MotorGroup aus ../main/motor_group.py.
Alle Treiber teilen DIR und EN, jeder Motor hat einen eigenen STEP-Pin.
Abbruch mit Ctrl+C.

Aufruf:
    python3 BallMotors.py          alle Motoren der Reihe nach
    python3 BallMotors.py 3        nur der Motor mit Index 3 (0 = erster Motor)
    python3 BallMotors.py --help   diese Beschreibung anzeigen
"""
import argparse
import sys
from pathlib import Path
from time import sleep

# ../main in den Suchpfad aufnehmen, damit motor_group gefunden wird
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "main"))

STEP_PINS = [17, 23, 5, 12, 19, 16, 21 ]   # GPIO17 = Motor 1, GPIO23 = Motor 2, ...
DIR_PIN = 27           # gemeinsam
EN_PIN = 22            # gemeinsam, aktiv-low


def parse_args():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "motor", nargs="?", type=int, choices=range(len(STEP_PINS)),
        metavar="MOTOR",
        help=f"Index des Motors, 0..{len(STEP_PINS) - 1}; "
             "ohne Angabe laufen alle Motoren der Reihe nach")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    # erst nach den Argumenten laden: --help funktioniert so auch ohne gpiozero
    from gpiozero import DigitalOutputDevice

    from motor_group import MotorGroup

    # nur der gewählte Motor oder alle
    motors = (range(len(STEP_PINS)) if args.motor is None
              else [args.motor])
    if args.motor is not None:
        print(f"Motor {args.motor} (STEP GPIO{STEP_PINS[args.motor]})")

    # EN ist aktiv-low: on() => Pin LOW => alle Treiber aktiv
    enable = DigitalOutputDevice(EN_PIN, active_high=False,
                                 initial_value=False)
    group = MotorGroup(STEP_PINS, DIR_PIN)
    try:
        enable.on()
        sleep(0.001)
        while True:
            for m in motors:                   # Motoren der Reihe nach
                group.rotate(90, motors=[m], speed=200)
                print(group.angles())
                sleep(0.5)
    except KeyboardInterrupt:
        print("Aborted")
    finally:
        enable.off()                           # alle Spulen stromlos
        group.close()
        enable.close()
