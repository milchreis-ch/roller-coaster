#!/bin/sh
# Startet das Hauptprogramm: Relais, Lift-Motor und Ball-Motoren
# Alle Argumente werden an das Python Programm weitergegeben, z.B. --help
cd "$(dirname "$0")" || exit 1
exec python3 "python-code/main/rollercoaster.py" "$@"
