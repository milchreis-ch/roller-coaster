#!/usr/bin/env python3
"""Test des Lift-Motors: lässt nur den Lift-Motor laufen.

Der Motor dreht um den angegebenen Winkel und stoppt dann. Der Lift geht
nur nach oben, deshalb sind keine negativen Werte erlaubt.
Der Motor braucht Spannung: zuerst TestRelais.py in einem zweiten
Terminal starten.
Verwendet die Klasse MotorGroup aus ../main/motor_group.py
(Gruppe mit einem einzigen Motor).
Abbruch mit Ctrl+C.

Aufruf:
    python3 LiftMotor.py                             Standardwerte
    python3 LiftMotor.py --degrees 720 --speed 450   2 Umdrehungen, schneller
    python3 LiftMotor.py --help                      diese Beschreibung anzeigen
"""
import argparse
import sys
from pathlib import Path
from time import sleep

# ../main in den Suchpfad aufnehmen, damit motor_group gefunden wird
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "main"))

STEP_PINS = [18]       # ein Motor
DIR_PIN = 4
EN_PIN = 22            # gemeinsam mit den Ball-Motoren, aktiv-low

DEFAULT_DEGREES = 3600000
DEFAULT_SPEED = 200


def degrees_arg(text):
    """Drehwinkel: darf nicht negativ sein (Lift geht nur nach oben)."""
    value = float(text)
    if value < 0:
        raise argparse.ArgumentTypeError("darf nicht negativ sein")
    return value


def speed_arg(text):
    """Geschwindigkeit: muss grösser als 0 sein."""
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("muss grösser als 0 sein")
    return value


def parse_args():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--degrees", type=degrees_arg, default=DEFAULT_DEGREES,
        help="Drehwinkel in Grad, nicht negativ (Standard: %(default)s)")
    parser.add_argument(
        "--speed", type=speed_arg, default=DEFAULT_SPEED,
        help="Geschwindigkeit, grösser als 0 (Standard: %(default)s)")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    # erst nach den Argumenten laden: --help funktioniert so auch ohne gpiozero
    from gpiozero import DigitalOutputDevice

    from motor_group import MotorGroup

    print(f"degrees: {args.degrees}, speed: {args.speed}")

    # EN ist aktiv-low: on() => Pin LOW => alle Treiber aktiv
    enable = DigitalOutputDevice(EN_PIN, active_high=False,
                                 initial_value=False)
    group = MotorGroup(STEP_PINS, DIR_PIN)
    try:
        enable.on()
        sleep(0.001)
        print(group.motors[0].steps_per_rev)
        group.rotate(degrees=args.degrees, speed=args.speed)
    except ValueError as ve:
        print("Error" + str(ve))
    except KeyboardInterrupt:
        print("Aborted")
    else:
        print("No Error")
    finally:
        enable.off()                           # Spulen stromlos
        group.close()
        enable.close()
