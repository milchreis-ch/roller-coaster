#!/bin/sh
# Test: Lift-Motor, optional mit --degrees und --speed
# Alle Argumente werden an das Python Programm weitergegeben, z.B. --help
cd "$(dirname "$0")" || exit 1
exec python3 "python-code/test/LiftMotor.py" "$@"
