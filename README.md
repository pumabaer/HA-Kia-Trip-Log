# Kia Trip Log

<img src="images/logo@2x.png" alt="Kia Trip Log" height="80">

**[English](#english) · [Deutsch](#deutsch)**

---

## English

Home Assistant integration that adds the **trip log of a Kia** to the custom integration
[Hyundai / Kia Connect](https://github.com/Hyundai-Kia-Connect/kia_uvo) (`kia_uvo`):
kilometres, driving time and speed for **today, this month and the last trip**.

Kia's server keeps a log of every trip. `kia_uvo` doesn't show it, although the library it
uses can query it. This integration runs that query and turns the answer into sensors.

### How it works

1. It uses the connection of the `kia_uvo` integration that is already running. **There is
   no second login**, and no password or token is stored or logged.
2. The trip log is read once per hour, right after midnight and after each trip.
3. The end of a trip is recognised by the engine state `kia_uvo` already has. The server
   needs a moment until a trip shows up, so it is asked after 2 minutes and, if the trip is
   still missing, again after 10 and 30 more minutes.

Only Kia's server is asked. **The car is not woken** and its 12 V battery is not used.

### Requirements

- Home Assistant 2025.6 or newer
- [Hyundai / Kia Connect](https://github.com/Hyundai-Kia-Connect/kia_uvo), set up and working

Tested with a Kia Ceed (combustion engine) in Europe with `kia_uvo` 4.4.0. Other Kia models
and Hyundai may work as well but are untested. Not every region and model offers a trip log.

### Entities

Each vehicle gets its own device "… Trip Log".

| Value | Today | This month | Last trip |
| --- | --- | --- | --- |
| Distance | ✓ | ✓ | ✓ |
| Driving time | ✓ | ✓ | ✓ |
| Idle time (engine on, standing) | ✓ | ✓ | ✓ |
| Average speed | ✓ | ✓ | ✓ |
| Top speed | ✓ | ✓ | ✓ |
| Number of trips | ✓ | ✓ | |
| Start time | | | ✓ |

| Entity | Content |
| --- | --- |
| Average per day this month | distance this month ÷ days of the month so far |
| Forecast this month | that average × days of the whole month |
| Button "Read trips now" | ask the server immediately |

"Trips today" lists all trips of the day in the attribute `trips`; "Trips this month" has the
number of trips per day in the attribute `days`. Both attributes are not kept in the history.

If the trip log can't be read, the sensors become **unavailable** and it is tried again every
5 minutes. Entity IDs follow the language of your Home Assistant.

### Installation

<!-- ha-marketplace:exclude-start -->
**1. Install** (Marketplace, or HACS before Home Assistant 2026.11):

[![Open Kia Trip Log in the Marketplace of your Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pumabaer&repository=HA-Kia-Trip-Log&category=integration)

Confirm adding the repository and install it. Restart Home Assistant if it asks you to; with
HACS a restart is always needed. The Marketplace needs a GitHub connection for this.

Without the button: add this repository as a custom repository (type *Integration*), or copy
the folder `custom_components/kia_trip_log` to `/config/custom_components/` and restart
Home Assistant.

**2. Set up:**
<!-- ha-marketplace:exclude-end -->

[![Add Kia Trip Log to your Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=kia_trip_log)

Or: *Settings → Devices & services → Add integration → Kia Trip Log*. There is nothing to
enter, just confirm. Hyundai / Kia Connect has to be set up before.

### Notes

- The server reports whole kilometres and whole minutes. The totals can therefore differ
  slightly from the odometer.
- Start and destination of a trip and the fuel consumption are not part of the trip log.
- The integration uses the inner structure of `kia_uvo`. If an update changes it, the trip
  log can fail until it is adapted; `kia_uvo` itself is not affected.
- The diagnostics download contains no vehicle identity and no driving data. Of the last
  error it only shows the type.
- This is a private project with no connection to Kia or Hyundai.

### Technical details

| File | Task |
| --- | --- |
| `api.py` | finds the vehicles of `kia_uvo`, reads month and day, builds the values |
| `coordinator.py` | decides when to read: hourly, midnight, after a trip, retry |
| `sensor.py`, `button.py` | the entities |
| `config_flow.py` | setup dialog |
| `diagnostics.py` | diagnostics download |

The query and the server's answers are described in [docs/trip-api.md](docs/trip-api.md).

Run the tests (all test data is invented):

```sh
pip install pytest-homeassistant-custom-component
python -m pytest
```

### Versions

Version numbers follow the Home Assistant scheme **year.month.patch**, e.g. `2026.12.0`
for the first version in December 2026 and `2026.12.1` for a fix in the same month.
Every version is a GitHub release; the changes are listed in the release notes. The release
is created automatically when the version in `manifest.json` changes on `main`.

### License

[MIT](LICENSE)

---

## Deutsch

Home-Assistant-Integration, die das **Fahrtenbuch eines Kia** zur Integration
[Hyundai / Kia Connect](https://github.com/Hyundai-Kia-Connect/kia_uvo) (`kia_uvo`)
ergänzt: Kilometer, Fahrzeit und Tempo für **heute, diesen Monat und die letzte Fahrt**.

Der Kia-Server führt über jede Fahrt Buch. `kia_uvo` zeigt das nicht an, obwohl die
verwendete Bibliothek es abfragen kann. Diese Integration führt die Abfrage aus und macht
aus der Antwort Sensoren.

### So funktioniert es

1. Genutzt wird die Verbindung der bereits laufenden Integration `kia_uvo`. **Es gibt keine
   zweite Anmeldung**, und Passwort oder Token werden weder gespeichert noch protokolliert.
2. Das Fahrtenbuch wird einmal pro Stunde, kurz nach Mitternacht und nach jeder Fahrt
   gelesen.
3. Das Ende einer Fahrt erkennt die Integration am Motorzustand, den `kia_uvo` ohnehin hat.
   Bis eine Fahrt auf dem Server steht, dauert es etwas. Deshalb wird nach 2 Minuten gefragt
   und, falls die Fahrt noch fehlt, nach 10 und 30 weiteren Minuten noch einmal.

Gefragt wird nur der Kia-Server. **Das Auto wird nicht geweckt**, die 12-V-Batterie wird
nicht belastet.

### Voraussetzungen

- Home Assistant 2025.6 oder neuer
- [Hyundai / Kia Connect](https://github.com/Hyundai-Kia-Connect/kia_uvo), eingerichtet und
  funktionierend

Getestet mit einem Kia Ceed (Verbrenner) in Europa und `kia_uvo` 4.4.0. Andere Kia-Modelle
und Hyundai können funktionieren, sind aber ungetestet. Nicht jede Region und jedes Modell
bietet ein Fahrtenbuch.

### Entitäten

Jedes Fahrzeug bekommt ein eigenes Gerät „… Fahrtenbuch“.

| Wert | Heute | Dieser Monat | Letzte Fahrt |
| --- | --- | --- | --- |
| Strecke | ✓ | ✓ | ✓ |
| Fahrzeit | ✓ | ✓ | ✓ |
| Leerlauf (Motor an, Auto steht) | ✓ | ✓ | ✓ |
| Durchschnittstempo | ✓ | ✓ | ✓ |
| Höchsttempo | ✓ | ✓ | ✓ |
| Anzahl der Fahrten | ✓ | ✓ | |
| Startzeit | | | ✓ |

| Entität | Inhalt |
| --- | --- |
| Durchschnitt pro Tag dieser Monat | Strecke dieses Monats ÷ bisherige Tage des Monats |
| Hochrechnung dieser Monat | dieser Durchschnitt × Tage des ganzen Monats |
| Knopf „Fahrten jetzt abrufen“ | Server sofort fragen |

„Fahrten heute“ enthält im Attribut `trips` alle Fahrten des Tages, „Fahrten dieser Monat“
im Attribut `days` die Anzahl der Fahrten je Tag. Beide Attribute werden nicht im Verlauf
gespeichert.

Ist das Fahrtenbuch nicht lesbar, werden die Sensoren **nicht verfügbar**, und es wird alle
5 Minuten erneut versucht. Die Entitäts-IDs richten sich nach der Sprache deines Home
Assistant.

### Installation

<!-- ha-marketplace:exclude-start -->
**1. Installieren** (Marketplace, vor Home Assistant 2026.11 HACS):

[![Kia Trip Log im Marketplace deines Home Assistant öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pumabaer&repository=HA-Kia-Trip-Log&category=integration)

Das Hinzufügen des Repositorys bestätigen und installieren. Home Assistant neu starten, wenn
es dazu auffordert; mit HACS ist der Neustart immer nötig. Der Marketplace braucht dafür
eine Verbindung zu GitHub.

Ohne den Knopf: dieses Repository als benutzerdefiniertes Repository (Typ *Integration*)
hinzufügen, oder den Ordner `custom_components/kia_trip_log` nach
`/config/custom_components/` kopieren und Home Assistant neu starten.

**2. Einrichten:**
<!-- ha-marketplace:exclude-end -->

[![Kia Trip Log zu deinem Home Assistant hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=kia_trip_log)

Oder: *Einstellungen → Geräte & Dienste → Integration hinzufügen → Kia Trip Log*. Es ist
nichts einzugeben, nur zu bestätigen. Hyundai / Kia Connect muss vorher eingerichtet sein.

### Hinweise

- Der Server meldet ganze Kilometer und ganze Minuten. Die Summen können deshalb leicht vom
  Kilometerstand abweichen.
- Start- und Zielort einer Fahrt und der Verbrauch gehören nicht zum Fahrtenbuch.
- Die Integration nutzt den inneren Aufbau von `kia_uvo`. Ändert ein Update diesen Aufbau,
  kann das Fahrtenbuch ausfallen, bis es angepasst ist. `kia_uvo` selbst ist davon nicht
  betroffen.
- Der Diagnose-Download enthält weder die Identität des Fahrzeugs noch Fahrdaten. Vom
  letzten Fehler zeigt er nur den Typ.
- Dies ist ein privates Projekt ohne Verbindung zu Kia oder Hyundai.

### Technik

| Datei | Aufgabe |
| --- | --- |
| `api.py` | findet die Fahrzeuge von `kia_uvo`, liest Monat und Tag, bildet die Werte |
| `coordinator.py` | entscheidet, wann gelesen wird: stündlich, Mitternacht, nach einer Fahrt, erneuter Versuch |
| `sensor.py`, `button.py` | die Entitäten |
| `config_flow.py` | Einrichtungsdialog |
| `diagnostics.py` | Diagnose-Download |

Abfrage und Antworten des Servers stehen in [docs/trip-api.md](docs/trip-api.md) (englisch).

Tests ausführen (alle Testdaten sind erfunden):

```sh
pip install pytest-homeassistant-custom-component
python -m pytest
```

### Versionen

Die Versionsnummer folgt dem Schema von Home Assistant: **Jahr.Monat.Patch**,
z. B. `2026.12.0` für die erste Version im Dezember 2026 und `2026.12.1` für eine
Korrektur im selben Monat. Jede Version ist ein GitHub-Release; die Änderungen stehen
in den Release-Notizen. Das Release entsteht automatisch, sobald sich die Version in
`manifest.json` auf `main` ändert.

### Lizenz

[MIT](LICENSE)
