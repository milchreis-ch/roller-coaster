#!/usr/bin/env python3
"""Test des Relais: schaltet nur das Relais (GPIO10) ein und wartet.

Solange das Relais eingeschaltet ist, erhalten alle Motoren Spannung.
Damit sind Einzeltests der Motoren möglich (LiftMotor.py, BallMotors.py
in einem zweiten Terminal starten).
Mit Enter wird das Relais wieder ausgeschaltet und das Programm beendet.

Aufruf:
    python3 TestRelais.py          Relais einschalten, auf Enter warten
    python3 TestRelais.py --help   diese Beschreibung anzeigen
"""
import argparse
from time import sleep

# --help: Beschreibung ausgeben
argparse.ArgumentParser(
    description=__doc__,
    formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

# erst nach den Argumenten laden: --help funktioniert so auch ohne gpiozero
from gpiozero import OutputDevice  # noqa: E402

relais = OutputDevice(10, active_high=False, initial_value=False)
relais.on()    # Pin LOW, Relais zieht an
print("on")

input("Press Enter to continue...")

relais.toggle()
relais.close()
print("off")
