# Entwicklung und Releases

## Aufbau

* `plugin/`: genau der Inhalt des LoxBerry-Plugin-ZIPs (im ZIP liegt er im Ordner `abholtermine/`)
  * `bin/umweltprofis.py`: Abfrage von www.ooe-umweltverbaende.at (Auswahllisten, Wohnort setzen, Termine parsen)
  * `bin/termine.py`: berechnet aus den Terminen alle MQTT-Werte (Tage, morgen, Erinnerung, Texte)
  * `bin/abholtermine_bridge.py`: Dienst (Abruf alle `refresh_hours`, MQTT, Live-Status für die Weboberfläche)
  * `bin/service.sh`: start/stop/restart/status/watchdog; startet die Bridge als Benutzer `loxberry`
  * `webfrontend/htmlauth/index.php`: Weboberfläche (Status, Einstellungen, Adress-Auswahl über Proxy zur Website)
  * `config/abholtermine.json`: Standardkonfiguration; `config/requirements.txt`: Python-Pakete (exakt gepinnt)
  * `icons/`: Logo „unsere Umwelt Profis“ von www.umweltprofis.at, auf 64/128/256/512 px skaliert
* `tests/`: Unit-Tests mit Ausschnitten der echten Website (`tests/fixtures/`)
* `tools/build_zip.py`: baut `dist/loxberry-plugin-abholtermine-<version>.zip`

Alle Textdateien brauchen LF-Zeilenenden (`.gitattributes` erzwingt das; `build_zip.py` bricht bei CRLF ab).

## Datenquelle

Die OpenData-Schnittstelle `data.umweltprofis.at/opendata/AppointmentService/AppointmentService.asmx` (XML-Link mit
Key) war bei der Entwicklung (11/2026) nicht erreichbar (HTTP 503). Verwendet werden die Abfragen der Website:

1. `was_wie_zu_entsorgen_ist.html?tx_ecxumweltprofis_pi2[controller]=Location&tx_ecxumweltprofis_pi2[action]=ajaxGetCities|ajaxGetStreets|ajaxGetHouseNumbers&…[district|city|street]=<id>` → JSON `[{uid, title}]`
2. `wann_wird_mein_abfall_abgeholt.html` laden (Sitzungs-Cookie + versteckte Formularfelder), Formular
   `choose-location-form` mit Bezirk/Ort/Straße/Hausnummer per POST senden → Antwort `redirect: <Bezirksseite>`
3. Bezirksseite laden: Tabelle `div-row-table` (row1 Abfallart, row2 Datum, row3 Intervall) für laufenden und nächsten Monat

Ändert sich die Website, schlagen die Tests mit neuen Fixtures fehl bzw. die Bridge meldet `bridge/error`.

**Domainwechsel (12/2026):** Die Website heißt jetzt www.ooe-umweltverbaende.at; www.umweltprofis.at leitet nur
weiter. Bei der Weiterleitung wird aus dem POST des Wohnort-Formulars ein GET – die Antwort ist dann die ganze
Seite statt `redirect:` (sieht aus wie `LocationRejected`). `fetch_calendar` folgt deshalb der Weiterleitung der
Startseite und schickt das Formular an die tatsächliche Adresse. `BASE_URL` (Python) und `AT_BASE` (PHP) gleich halten.

**Die IDs sind nicht dauerhaft:** die Website vergibt die IDs von Orten, Straßen und Hausnummern bei
Datenaktualisierungen neu (beobachtet 11/2026: Traun 100820 → 101238). Mit einer veralteten ID antwortet das
Formular mit einer ganzen Seite statt `redirect:` oder (seit 12/2026, Lohnsburg 105600 → 110456) mit HTTP 400
(beides → `LocationRejected`). Die Bridge sucht dann über die
gespeicherten Namen (`resolve_location`) die neuen IDs, schreibt sie in die Konfiguration und ruft erneut ab.
Die Weboberfläche wählt in den Listen ebenfalls über den Namen aus, wenn die gespeicherte ID fehlt.
Bei anderen Fehlern speichert die Bridge die zuletzt geladene Seite in `REPLACELBPDATADIR/fehlerseite.html`.

## Laufzeit

* Python-Umgebung: `REPLACELBPDATADIR/venv` (von `postinstall.sh` mit `python3 -m venv` angelegt)
* Termin-Zwischenspeicher: `REPLACELBPDATADIR/termine.json` (übersteht Neustarts, verhindert unnötige Abrufe)
* Live-Status: `/dev/shm/loxberry-plugin-abholtermine/status.json`
* „Jetzt abrufen“ in der Weboberfläche legt `REPLACELBPDATADIR/refresh.flag` an, die Bridge holt dann sofort neu
* Log: `REPLACELBPLOGDIR/abholtermine.log`

## Tests

```bash
python -m unittest discover -s tests -v
python tools/build_zip.py
python plugin/bin/umweltprofis.py cities 9      # Live-Abfrage: Orte im Bezirk Linz-Land
```

Die CI (`.github/workflows/release.yml`) führt Tests und Build mit Python 3.11 (LoxBerry 3) und 3.13 (LoxBerry 4)
aus und prüft Shell- und PHP-Syntax.

## Neue Version veröffentlichen

1. In `plugin/plugin.cfg` `VERSION=` erhöhen und committen.
2. `git tag v0.1.1 && git push origin main --tags`
3. Der Workflow prüft, ob Tag und `VERSION` übereinstimmen, baut das ZIP, legt das GitHub-Release an und
   setzt `release.cfg` auf `main`. Ab dann bieten die LoxBerrys das Update an.

## Pfade

Nie `/opt/loxberry` fest eintragen. Stattdessen die Platzhalter verwenden, die der LoxBerry bei der
Installation ersetzt: `REPLACELBHOMEDIR`, `REPLACELBPBINDIR`, `REPLACELBPCONFIGDIR`, `REPLACELBPDATADIR`,
`REPLACELBPLOGDIR`.
