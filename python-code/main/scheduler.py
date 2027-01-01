#!/usr/bin/env python3
"""Cron-Scheduler für Container: startet Jobs als Subprozess.

Konfiguration (Priorität):
1. TOML-Datei unter $SCHEDULER_CONFIG (Default /config/schedule.toml)
2. Env: CRON_SCHEDULE, JOB_COMMAND, JOB_TIMEOUT, JOB_HOLIDAYS

Wochentage IMMER als Namen angeben (mon-fri): APScheduler 3.x zählt
numerisch ab Montag=0, "1-5" wäre dort Di-Sa.
"""
from __future__ import annotations

import logging
import os
import shlex
import signal
import subprocess
import threading
import tomllib
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

TZ = ZoneInfo(os.environ.get("TZ", "Europe/Zurich"))
CONFIG = Path(os.environ.get("SCHEDULER_CONFIG", "/config/schedule.toml"))

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("scheduler")

_running: dict[str, subprocess.Popen] = {}
_lock = threading.Lock()


def load_jobs() -> list[dict]:
    if CONFIG.exists():
        with CONFIG.open("rb") as f:
            jobs = tomllib.load(f).get("job", [])
        log.info("Konfiguration aus %s: %d Job(s)", CONFIG, len(jobs))
    else:
        if "CRON_SCHEDULE" not in os.environ:
            raise SystemExit(
                f"Keine Konfiguration: {CONFIG} fehlt und CRON_SCHEDULE "
                "ist nicht gesetzt")
        jobs = [{
            "name": "default",
            "schedule": os.environ["CRON_SCHEDULE"],
            "command": os.environ.get("JOB_COMMAND", "python /app/rollercoaster.py"),
            "timeout": int(os.environ.get("JOB_TIMEOUT", "0")) or None,
            "holidays": os.environ.get("JOB_HOLIDAYS") or None,
        }]
        log.info("Konfiguration aus Env")
    for job in jobs:
        if isinstance(job["command"], str):
            job["command"] = shlex.split(job["command"])
    return jobs


def make_trigger(expr: str) -> CronTrigger:
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError(f"Cron-Ausdruck braucht 5 Felder: {expr!r}")
    if any(c.isdigit() for c in fields[4]):
        raise ValueError(f"Wochentage als Namen angeben (mon-fri), nicht {fields[4]!r}")
    return CronTrigger.from_crontab(expr, timezone=TZ)


def is_holiday(spec: str | None) -> str | None:
    """spec z. B. 'CH-TG'. Liefert den Feiertagsnamen oder None."""
    if not spec:
        return None
    import holidays  # nur laden, wenn verwendet

    country, _, subdiv = spec.partition("-")
    cal = holidays.country_holidays(country, subdiv=subdiv or None)
    return cal.get(date.today())


def run_job(job: dict) -> None:
    name = job["name"]
    if holiday := is_holiday(job.get("holidays")):
        log.info("%s übersprungen: Feiertag (%s)", name, holiday)
        return
    log.info("%s startet: %s", name, shlex.join(job["command"]))
    proc = subprocess.Popen(job["command"])
    with _lock:
        _running[name] = proc
    try:
        rc = proc.wait(timeout=job.get("timeout"))
        log.log(logging.INFO if rc == 0 else logging.ERROR, "%s beendet, rc=%s", name, rc)
    except subprocess.TimeoutExpired:
        log.error("%s Timeout nach %ss, beende", name, job["timeout"])
        _stop(proc)
    finally:
        with _lock:
            _running.pop(name, None)


def _stop(proc: subprocess.Popen, grace: float = 10) -> None:
    """SIGTERM, damit der Job Motoren sauber abschaltet; danach SIGKILL."""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> None:
    scheduler = BlockingScheduler(timezone=TZ)
    for job in load_jobs():
        trigger = make_trigger(job["schedule"])
        scheduler.add_job(
            run_job, trigger, args=[job], id=job["name"],
            max_instances=1,          # kein Parallellauf desselben Jobs
            coalesce=True,            # verpasste Läufe nicht nachholen
            misfire_grace_time=60,
        )
        log.info("%s geplant: %r, nächster Lauf %s",
                 job["name"], job["schedule"],
                 trigger.get_next_fire_time(None, datetime.now(TZ)))

    def shutdown(signum, _frame):
        # Docker sendet SIGTERM bei `docker stop`. Python als PID 1 hat sonst keinen Handler.
        log.info("Signal %s: stoppe laufende Jobs und Scheduler", signal.Signals(signum).name)
        with _lock:
            procs = list(_running.values())
        for p in procs:
            _stop(p)
        scheduler.shutdown(wait=False)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    scheduler.start()


if __name__ == "__main__":
    main()
