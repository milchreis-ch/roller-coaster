#!/usr/bin/env python3
"""Roller-Coaster: Hauptprogramm für Relais, Lift-Motor und 7 Ball-Motoren.

LiftGroup (1 Motor) und BallGroup (7 Motoren) mit A4988 am Raspberry Pi 4.

Ablauf:
  1. Relais (GPIO10) einschalten: die Motoren erhalten Spannung
  2. 2 Sekunden warten
  3. Lift-Motor dreht endlos, die Ball-Motoren drehen der Reihe nach je 90°
  4. Nach Ablauf der Ausführungsdauer (--exec-time, ab Start des Lifts)
     endet das Programm
  5. Bei Programmende werden die Treiber und das Relais ausgeschaltet

Jede Gruppe hat ihren eigenen DIR-Pin, alle Treiber teilen denselben EN-Pin.
Der Lift läuft endlos in einem eigenen Thread, die Bälle im Hauptthread.
Abbruch mit Ctrl+C.

Aufruf:
    python3 rollercoaster.py                  Programm starten (180 Sekunden)
    python3 rollercoaster.py --exec-time 60   nach 60 Sekunden beenden
    python3 rollercoaster.py --help           diese Beschreibung anzeigen
"""
import argparse
import signal
import sys
from threading import Event, Thread, Timer
from time import sleep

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

DEFAULT_EXEC_TIME = 180                    # Ausführungsdauer, s


def run_lift(group, stop):
    """Dreht den Lift, bis `stop` gesetzt ist."""
    try:
        while not stop.is_set():
            group.rotate(360, speed=LIFT_SPEED)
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


def exec_time_arg(text):
    """Ausführungsdauer in Sekunden: muss grösser als 0 sein."""
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("muss grösser als 0 sein")
    return value


def exec_time_elapsed(stop):
    """Wird vom Timer aufgerufen: stoppt Lift und Bälle."""
    print("Execution time elapsed")
    stop.set()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--exec-time", type=exec_time_arg, default=DEFAULT_EXEC_TIME,
        metavar="N",
        help="Ausführungsdauer in Sekunden ab Start des Lifts "
             "(Standard: %(default)s)")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()                    # --help: Beschreibung ausgeben

    # erst nach den Argumenten laden: --help funktioniert so auch ohne gpiozero
    from gpiozero import DigitalOutputDevice
    from gpiozero import OutputDevice

    from motor_group import MotorGroup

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
        lift_group = MotorGroup(LIFT_STEP_PINS, LIFT_DIR_PIN)
        ball_group = MotorGroup(BALL_STEP_PINS, BALL_DIR_PIN)
        stop = Event()
        lift_thread = Thread(target=run_lift, args=(lift_group, stop))
        # setzt `stop`, sobald die Ausführungsdauer abgelaufen ist
        exec_timer = Timer(args.exec_time, exec_time_elapsed, args=(stop,))
        exec_timer.daemon = True

        try:
            enable.on()
            sleep(0.001)
            lift_thread.start()
            exec_timer.start()             # Ausführungsdauer läuft ab hier
            run_balls(ball_group, stop)
        except KeyboardInterrupt:
            print("Aborted")
        finally:
            exec_timer.cancel()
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
