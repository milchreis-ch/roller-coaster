# Zeitsteuerung des Roller-Coasters (Docker)

Der Roller-Coaster läuft auf dem Raspberry Pi 4 zu festen Zeiten automatisch.
Ein Docker-Container enthält den Scheduler und das Programm; **wann** und **wie lange**
gefahren wird, steht in einer einzigen Datei: [`schedule.toml`](../schedule.toml).

## So funktioniert es

- `scheduler.py` läuft dauerhaft im Container und startet `rollercoaster.py` nach Zeitplan.
- Docker startet den Container nach jedem Boot des Pi wieder (`restart: unless-stopped`).
- Das Image `rollercoaster:latest` wird auf dem Pi gebaut und bleibt lokal. Es muss
  nirgends veröffentlicht werden.

| Datei | Zweck |
|---|---|
| `schedule.toml` | Zeitplan, Laufzeit, Feiertage – die Konfiguration |
| `compose.yaml` | Betrieb des Containers (GPIO, Neustart, Logs) |
| `Dockerfile` | Bauanleitung für das Image |
| `python-code/requirements.txt` | Python-Bibliotheken im Image |
| `python-code/main/scheduler.py` | Scheduler (Zeitplan, Feiertage, Timeout, sauberes Stoppen) |
| `python-code/main/rollercoaster.py` | das Programm, das die Motoren steuert |

## Einmalig: Pi einrichten

Voraussetzung ist Raspberry Pi OS 64-bit (`uname -m` zeigt `aarch64`).

```bash
# Docker installieren
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER      # danach ab- und wieder anmelden
sudo systemctl enable docker       # Docker startet bei jedem Boot

# Zeitzone des Pi prüfen
timedatectl

# Projekt holen und starten
git clone git@github.com:milchreis-ch/roller-coaster.git
cd roller-coaster
docker compose up -d --build
```

## Zeitplan ändern

`schedule.toml` bearbeiten, dann:

```bash
docker compose restart
```

```toml
[[job]]
name = "rollercoaster"
schedule = "30 7 * * mon-fri"
command = ["python", "/app/rollercoaster.py", "--exec-time", "180"]
timeout = 240
holidays = "CH-TG"
```

| Feld | Bedeutung |
|---|---|
| `name` | frei wählbar, erscheint im Log; pro Job eindeutig |
| `schedule` | Minute, Stunde, Tag, Monat, Wochentag (Cron-Schreibweise) |
| `command` | was gestartet wird; `--exec-time` ist die Laufzeit in Sekunden |
| `timeout` | Sicherheitsnetz in Sekunden; muss grösser sein als `--exec-time` |
| `holidays` | optional: an Feiertagen überspringen, z. B. `CH-TG` für den Thurgau |

Beispiele für `schedule`:

| Ausdruck | Bedeutung |
|---|---|
| `30 7 * * mon-fri` | Montag bis Freitag um 07:30 |
| `0 8-18 * * mon-fri` | Montag bis Freitag stündlich von 08 bis 18 Uhr |
| `*/15 * * * *` | alle 15 Minuten |
| `0 12 * * sat,sun` | Samstag und Sonntag um 12:00 |

> **Wochentage immer als Namen** (`mon-fri`). Der Scheduler lehnt Zahlen ab, weil die
> verwendete Bibliothek anders zählt als Cron (`1-5` wäre dort Dienstag bis Samstag).

Mehrere Zeitpläne sind möglich: einfach einen weiteren `[[job]]`-Block anhängen.

## Betrieb

```bash
docker compose up -d --build     # bauen und starten (auch nach git pull)
docker compose logs -f           # Logs live ansehen
docker compose restart           # nach Änderung an schedule.toml
docker compose stop              # stoppen; ein laufender Lauf wird sauber beendet
docker compose down              # stoppen und Container entfernen (bleibt auch nach Reboot aus)
```

Zum Testen den Zeitplan vorübergehend auf die nächsten Minuten setzen
(z. B. `*/2 * * * *` mit `--exec-time 20`), `docker compose restart` ausführen
und im Log mitverfolgen.

## Wichtige Punkte

- **Stoppen:** Bei `docker compose stop` gibt der Scheduler das Signal an den laufenden
  Lauf weiter. `rollercoaster.py` schaltet Treiber und Relais aus („Power off“ im Log).
- **Kein Parallellauf:** Ein Job startet nicht, solange sein vorheriger Lauf noch läuft.
- **Verpasste Läufe** (Pi war aus) werden nicht nachgeholt.
- **GPIO belegt:** Während eines geplanten Laufs dürfen `rollercoaster.sh` und die
  Test-Scripts (`test-*.sh`) nicht gleichzeitig laufen. Für Tests von Hand vorher
  `docker compose stop` ausführen.
- **Zeitzone:** Der Container rechnet in `Europe/Zurich` (in `compose.yaml` einstellbar).
- **GPIO im Container:** Zugriff über `/dev/gpiochip0`, ohne `--privileged`.

## Entscheid: warum Docker

Geprüft wurden vier Varianten. Gewählt ist Docker, weil alles im Repo versioniert ist
und eine einzige Datei die Zeitsteuerung konfiguriert.

| Kriterium | Cron (`/etc/cron.d`) | systemd-Timer + Service | scheduler.py als systemd-Service | **Docker + scheduler.py** |
|---|---|---|---|---|
| Konfiguration | Cron-Datei + Install-Script | 2 Unit-Dateien + Install-Script | `schedule.toml` + 1 Unit-Datei | **nur `schedule.toml`** |
| Alles im Repo versioniert | ja, aber Kopie nach `/etc` | ja, aber Kopie nach `/etc` | teilweise (venv auf dem Pi) | **ja, inkl. Laufzeitumgebung** |
| Abhängigkeiten | venv von Hand | venv von Hand | venv von Hand | **im Image** |
| Timeout | nein | ja | ja | **ja** |
| Feiertage überspringen | selbst programmieren | selbst programmieren | ja | **ja** |
| Kein Parallellauf | `flock` von Hand | ja | ja | **ja** |
| Logs | Datei umleiten | journald | journald | `docker compose logs` |
| Neuer Pi einrichten | venv + Install-Script | venv + Install-Script | venv + Unit | Docker + `docker compose up -d` |
| Zusatzaufwand | minimal | gering | gering | Docker-Daemon, Image-Build, eigener Scheduler |

Verworfen: Cron (kein Timeout, keine Feiertage, Logs von Hand), systemd-Timer (schlank,
aber Konfiguration ausserhalb des Repos in `/etc` und Feiertage selbst zu programmieren)
und der Scheduler ohne Docker (venv und Unit-Datei auf dem Pi von Hand zu pflegen).
