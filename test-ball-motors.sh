#!/bin/sh
# Test: Ball-Motoren, optional mit Motor-Index 0..6
# Alle Argumente werden an das Python Programm weitergegeben, z.B. --help
cd "$(dirname "$0")" || exit 1
exec python3 "python-code/test/BallMotors.py" "$@"
