#!/bin/sh
# Test: schaltet nur das Relais ein und wartet auf Enter
# Alle Argumente werden an das Python Programm weitergegeben, z.B. --help
cd "$(dirname "$0")" || exit 1
exec python3 "python-code/test/TestRelais.py" "$@"
