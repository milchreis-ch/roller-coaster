# Image für die Zeitsteuerung des Roller-Coasters.
# Build-Kontext ist das Root-Verzeichnis des Repos: docker compose build
FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Europe/Zurich \
    GPIOZERO_PIN_FACTORY=lgpio

# tzdata für die Zeitzone
RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY python-code/requirements.txt .
RUN pip install -r requirements.txt
# scheduler.py, rollercoaster.py, motor_group.py, a4988.py
COPY python-code/main/ ./

CMD ["python", "scheduler.py"]
