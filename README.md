# Wetter-App (privat) – Datensammler, Trefferquote, „Jetzt“, Website und Widget

Diese Wetter-App ist nur für mich (Wien und Salzburg). Phase 1 baut das Fundament:
Alle 3 Stunden holt ein kleines Programm auf GitHub die Prognosen von vier Wettermodellen und die
tatsächlichen Messwerte der nächsten Wetterstation. Daraus wird laufend berechnet,
**welchem Modell ich an meinen Orten wie weit trauen kann.**

Phase 2 baut darauf auf: Aus den Messwerten, einer Radar-gestützten Kurzfristprognose und den Modellen entsteht pro Ort eine kleine
Datei `weather.json` mit dem aktuellen Wetter, **einem Satz** („Trocken bis 17 Uhr, danach Regen, Jacke reicht.“) und der
Übereinstimmung der Modelle („3 von 4 Modellen sagen Regen“).

Alles läuft kostenlos auf GitHub (Actions). Es gibt keinen eigenen Server und keine API-Schlüssel.

---

## Datenquellen und Lizenzen

| Was | Quelle | Lizenz / Grenzen |
|---|---|---|
| Prognosen | [Open-Meteo](https://open-meteo.com) (`api.open-meteo.com`) | CC BY 4.0, nur nicht-kommerziell (private Nutzung ist ok), unter 10.000 Abrufe pro Tag. Wir brauchen 16 pro Tag (2 Orte × 8 Läufe). |
| Messwerte | [GeoSphere Austria Data Hub](https://data.hub.geosphere.at), Datensatz `tawes-v1-10min` | CC BY 4.0, **Quellenangabe „GeoSphere Austria“ nötig**. Limit 5 Abrufe pro Sekunde und 240 pro Stunde; wir brauchen 8 pro Tag. Es sind **ungeprüfte Rohdaten** der Stationen. |

| Kurzfrist-Regen (Nowcast) | GeoSphere **INCA Nowcast** (`nowcast-v1-15min-1km`), Punktabfrage | CC BY 4.0, Quellenangabe „GeoSphere Austria“. 1 km, 15-Minuten-Schritte, ca. 3 Stunden voraus, alle 15 Minuten neu. Ein reines Radarbild gibt es im GeoSphere-Hub nicht; INCA kombiniert Radar und Stationen. |

**Modelle** (so heißen sie in der Open-Meteo-Schnittstelle):

| Modell | Auflösung | Reichweite | Bemerkung |
|---|---|---|---|
| `geosphere_claef_austria` | 1 km | ca. 60 h | GeoSphere C-LAEF, speziell für Österreich |
| `icon_d2` | 2 km | 48 h | DWD |
| `icon_eu` | 6,5 km | 5 Tage | DWD (verwandt mit ICON-D2, also nicht ganz unabhängig) |
| `ecmwf_ifs` | 9 km | 15 Tage | Europäisches Zentrum, weltweites Modell |

> **Wichtig:** Das GeoSphere-Modell **AROME Austria wurde am 04.11.2026 eingestellt**. Ersatz ist C-LAEF.
> Das steht so in der Open-Meteo-Dokumentation und wurde von mir geprüft.

**Messstationen** (die Stadtmitte hat keine eigene Station, die Werte stammen von der nächsten):

| Ort | Hauptstation | Abstand zur Stadtmitte | Ersatzstation (nur wenn ein Wert fehlt) |
|---|---|---|---|
| Wien | WIEN-INNERE STADT (11034, 177 m) | ca. 1,2 km | WIEN/HOHE WARTE (11035), ca. 4,7 km |
| Salzburg | SALZBURG-FREISAAL (11350, 419 m) | ca. 2,0 km | SALZBURG-FLUGHAFEN (11150), ca. 4,1 km |

---

## Einrichtung Schritt für Schritt

Du brauchst nur einen GitHub-Account und einen Webbrowser. Es muss nichts installiert werden.

### Schritt 1: Leeres Repository auf GitHub anlegen

1. Öffne <https://github.com/new> (du musst eingeloggt sein).
2. **Repository name:** `wetter-app`
3. **Private** reicht für Phase 1 (so hat Claude es angelegt, weil Claude in dieser Umgebung nur private Repositories anlegen darf).
   Es darf aber auch **Public** sein, es stehen nur Wetterdaten und die Stadtmitte-Koordinaten darin. Für GitHub Pages (Phase 3) braucht man
   meines Wissens im kostenlosen GitHub-Plan ein öffentliches Repository. Umstellen geht später unter **Settings → General → ganz unten
   „Danger Zone“ → Change repository visibility**.
4. **Alle drei Häkchen darunter leer lassen** (kein README, keine .gitignore, keine Lizenz hinzufügen).
5. Auf **Create repository** klicken.

### Schritt 2: Den Code hochladen

Sag Claude Bescheid, dass das Repository `wetter-app` existiert. Claude hängt es an diese Sitzung an und lädt
den fertigen Code hoch. Danach siehst du die Dateien auf der Repository-Seite.

<details>
<summary>Alternative: selbst hochladen (nur wenn du Git auf deinem Computer hast)</summary>

```bash
cd wetter-app
git remote add origin https://github.com/DEIN-NAME/wetter-app.git
git push -u origin main
```
</details>

### Schritt 3: Actions einschalten

1. Im Repository oben auf den Reiter **Actions** klicken.
2. Falls ein grüner Knopf **„I understand my workflows, go ahead and enable them“** erscheint: draufklicken.
3. In der linken Liste sollten jetzt **„Collect weather data“** und **„Tests“** stehen.

### Schritt 4: Den ersten Lauf von Hand starten

1. Links auf **Collect weather data** klicken.
2. Rechts auf **Run workflow** klicken, dann im kleinen Fenster nochmal auf den grünen Knopf **Run workflow**.
3. Nach ein paar Sekunden erscheint ein Eintrag mit gelbem Kreis. Warte, bis er **grün mit Häkchen** ist (ca. 1 Minute).

Ab jetzt läuft das Programm **automatisch alle 3 Stunden** (um :23 nach 0, 3, 6, 9, 12, 15, 18, 21 Uhr UTC). GitHub kann
einen Lauf um bis zu etwa eine halbe Stunde verzögern oder selten auslassen. Das ist ok, fehlende Messwerte werden beim nächsten Lauf nachgeholt.

### Schritt 5: Ergebnis ansehen

* **Direkt im Lauf:** Auf den grünen Eintrag klicken. Auf der Seite steht unter **Summary** die aktuelle Auswertungstabelle.
* **Als Datei:** Auf dem Reiter **Code** links oben das Feld mit **main** anklicken, den Branch **data** wählen, dann Ordner
  `evaluation` und die Datei `summary.md` öffnen. Die rohen Daten liegen in `forecasts/` und `observations/` (eine CSV-Datei pro Monat, öffnet auch in Excel/Numbers).

---

## Phase 2: `weather.json` („Jetzt“ und Zusammenfassung)

**Wo liegt die Datei?** Auf dem Branch `live`, pro Ort eine Datei: `wien/weather.json` und `salzburg/weather.json`. Das Repository ist öffentlich,
darum sind sie ohne Anmeldung erreichbar, zum Beispiel
`https://raw.githubusercontent.com/Average-C0der/wetter-app/live/wien/weather.json`. Der Branch enthält immer nur die neueste Version.

**Wer aktualisiert sie?** Zwei Workflows: *Collect weather data* (alle 3 Stunden, sammelt und baut) und *Refresh live weather*
(alle 30 Minuten, holt nur frische Messwerte und den Nowcast und baut neu). Beide kann man auch von Hand starten (Actions → Workflow → Run workflow).

**Was steht drin?**

| Feld | Inhalt |
|---|---|
| `now` | Aktuelles Wetter **aus der Messung**, nicht aus einem Modell: Temperatur, Feuchte, Wind, Böen, Luftdruck, Niederschlag der letzten 30/60 Minuten, `raining_now`. Dazu Station, **Entfernung** zur Stadtmitte, **Alter** der Messung in Minuten. Fehlt der Station ein einzelner Wert, kommt er von der Ersatzstation (steht unter `substitutions`). |
| `summary.text` | Ein Satz auf Deutsch, z. B. „Trocken bis 17 Uhr, danach Regen, Jacke reicht.“ |
| `summary.agreement` | „3 von 4 Modellen sagen Regen (zwischen 17 und 18 Uhr)“. **Bewusst keine Prozentzahl**, weil jeder Anbieter Prozent anders definiert. |
| `nowcast` | Die 15-Minuten-Werte der Kurzfristprognose (nur ja/nein-Regen wird genutzt, siehe unten). |
| `forecast` | 48 Stunden, pro Modell: Temperatur, Niederschlag, Wind, Böen, Bewölkung; dazu je Stunde Anzahl Modelle, Regenstimmen und Mediane. Das ist die Grundlage für den Zeitstrahl und den Modellvergleich. |
| `problems` | Alles, was nicht geklappt hat (z. B. „Nowcast nicht erreichbar“). Leer = alles in Ordnung. |

**So entsteht der Satz** (feste Regeln, keine KI, jede Aussage ist nachvollziehbar):

* Jedes Modell „stimmt“ pro Stunde für Regen, wenn es mindestens 0,1 mm vorhersagt. **Regen wahrscheinlich** = klare Mehrheit (3 von 4), **Regen möglich** = einzelne Stimmen.
* Regnet es **jetzt**, entscheidet die **Messung** (Summe der letzten 30 Minuten ab 0,1 mm), nicht ein Modell. Wenn die Modelle den Regen verpassen, zeigt das die Zeile „Modelle“ ehrlich an (z. B. „0 von 4“).
* Die ersten ca. 3 Stunden kommen aus dem **Nowcast** (15-Minuten-Raster), danach aus den Stunden-Stimmen der Modelle.
* Am Übergang vom Nowcast zu den Modellen sagt der Satz „**mindestens** bis …“, wenn der Nowcast dort noch Regen zeigt. Ein Ende, das niemand kennt, wird nicht behauptet.
* **Kleidung** nach der mittleren Temperatur der nächsten Stunden: unter 0 °C Winterjacke, bis 7 °C warme Jacke, bis 14 °C Jacke, bis 20 °C leichte Jacke, darüber T-Shirt.
  Bei Regen kommt Regenschutz dazu (bei starkem Regen „Regenjacke oder Schirm“, bei Böen ab 50 km/h „Regenjacke statt Schirm“), bei Frost und Sturmböen ein Hinweis. Das sind feste Voreinstellungen; ein persönliches Gefühlt-Profil kommt später.
* Zeiten sind Wiener Ortszeit, 24-Stunden-Format.

**Wichtige Grenzen (ehrlich):**

* **Kein Live-Wert.** Die Datei wird alle 30 Minuten (und beim Sammeln) erneuert, GitHub kann das verzögern. Das **Alter der Messung** steht deshalb immer dabei. Ein Widget auf dem iPhone aktualisiert sich außerdem nur, wann iOS es erlaubt.
* **Zwischenspeicher:** Die öffentliche Adresse (`raw.githubusercontent.com`) liefert eine Datei bis zu **5 Minuten lang** unverändert aus (gemessen: `Cache-Control: max-age=300`). Direkt im Branch `live` auf GitHub ist sie immer aktuell.
* **GitHub-Zeitplan:** Bei diesem Repository hat GitHub die geplanten Läufe bis zum 14.12.2026 mittags nicht von selbst gestartet (0 Läufe in über 12 Stunden, Ursache unbekannt). Als Ersatz löst Claude die Workflows stündlich aus, solange diese Sitzung besteht. Wer das später ohne Claude will: im Reiter Actions von Hand „Run workflow“ drücken.
* **Nowcast-Einheit nicht bestätigt:** Die GeoSphere-Beschreibung sagt nicht ausdrücklich, ob `rr` Millimeter pro 15 Minuten oder pro Stunde ist (die Einheit `kg m-2` spricht für „Menge pro Schritt“). Deshalb nutze ich den Nowcast nur grob (Regen ja/nein, ab wann, bis wann) und zeige keine Intensität daraus an. Auch ob ein Wert die 15 Minuten *vor* oder *nach* seinem Zeitstempel meint, ist offen; die Zeitangaben sind darum auf eine Viertelstunde genau.
* **Die Modelle sind noch nicht gewichtet.** Alle zählen gleich. Erst wenn die Trefferquote aus Phase 1 genug Daten hat, kann das Gewicht daran hängen.
* Die Station liegt nicht an der Stadtmitte; „Jetzt“ ist der Wert dieser Station.

## Phase 3: Website (App auf dem iPhone) und Widget

**Adresse der Website:** <https://average-c0der.github.io/wetter-app/> (GitHub Pages, liefert den Branch `live` aus).
Dort liegt alles zusammen: die Seite, `wien/weather.json`, `salzburg/weather.json`, `evaluation.json` und das Widget-Skript `Wetter.js`.
Jeder Lauf der beiden Workflows ersetzt den Branch `live` komplett und aktualisiert damit auch die Seite.

### Die Seite als App auf den Home-Bildschirm (iPhone)

1. Auf dem iPhone in **Safari** die Adresse oben öffnen. (Es muss Safari sein, andere Browser können das nicht immer.)
2. Unten auf das **Teilen-Symbol** (Quadrat mit Pfeil nach oben) tippen.
3. Nach unten scrollen und **„Zum Home-Bildschirm“** wählen, dann oben rechts **„Hinzufügen“**.
4. Ab jetzt öffnet das Symbol „Wetter“ die Seite wie eine App, ohne Adressleiste. Sie startet auch ohne Netz mit dem zuletzt gespeicherten Stand.

Was die Seite zeigt: oben das aktuelle Wetter aus der Messung mit dem Satz, der Modellübereinstimmung, Station samt Entfernung und Alter der Messung
und den Regenstreifen der nächsten 3 Stunden; darunter ein Diagramm der nächsten 48 Stunden (Temperatur, Regen, Wind, mit Finger scrubben, viermal
dieselbe feste Farbe pro Modell), dazu eine Tabellenansicht; zuletzt die gemessene Trefferquote pro Modell und Vorlaufzeit. Hell und Dunkel folgen der Einstellung des iPhones.
Kein Tracking, keine Werbung, keine Cookies; gespeichert wird nur die zuletzt geladene Datei auf dem Gerät.

### Das Widget (Home- und Sperrbildschirm)

Das Widget läuft über die kostenlose App **Scriptable** und liest dieselben `weather.json`.

1. **Scriptable** aus dem App Store laden und einmal öffnen.
2. Auf der Website ganz unten im Bereich „Widget“ auf **„Code kopieren“** tippen. Das legt den Widget-Code in die Zwischenablage.
3. In Scriptable oben rechts auf **+** tippen, den Code **einfügen**, oben den Namen **Wetter** eingeben. Fertig. (Probelauf: das Dreieck unten rechts.)
4. **Home-Bildschirm:** Leere Stelle lange drücken → oben links **+** → „Scriptable“ → Größe wählen (klein oder mittel) → „Widget hinzufügen“. Dann das Widget antippen und einstellen:
   *Script* = Wetter, *Parameter* = `wien` oder `salzburg` (leer = Wien).
5. **Sperrbildschirm (iOS 16 oder neuer):** Sperrbildschirm lange drücken → „Anpassen“ → Bereich unter der Uhr oder über der Uhr antippen → „Scriptable“ → Widget wählen → ebenfalls antippen und Script/Parameter einstellen.
   Es gibt drei Formen: rund (nur Temperatur), rechteckig (Temperatur und Satz) und eine Textzeile (z. B. „5° Regen endet bald“).

Falls „Code kopieren“ nicht klappt: Die Datei `Wetter.js` auf der Website öffnen, Text lange drücken, „Alles auswählen“, „Kopieren“.

**Ehrlich zum Widget:**

* **Nicht live.** iOS entscheidet, wann ein Widget sich erneuert, meist alle 15 bis 60 Minuten, manchmal seltener. Das Widget bittet um 15 Minuten, bekommt es aber nicht garantiert.
  Deshalb steht immer dabei, **wie alt die Messung ist**. Ist die Datei älter als 3 Stunden, erscheint ein Warnzeichen; ohne Netz zeigt das Widget den zuletzt gespeicherten Stand mit „Offline“.
* **Nicht auf einem echten iPhone getestet.** Ich habe die Logik und alle Texte mit einem nachgebauten Scriptable gegen echte Daten geprüft und jeden verwendeten Funktionsnamen gegen die Scriptable-Typdefinitionen abgeglichen.
  Wie es auf deinem Display aussieht (Schriftgrößen, Umbrüche), kann ich nicht sehen. Wenn etwas abgeschnitten ist, sag mir Gerät und Größe, dann passe ich es an.
* Die offizielle Scriptable-Dokumentation war am 14.12.2026 nur teilweise erreichbar (die Seite `docs.scriptable.app` lieferte eine 404-Fehlerseite).

### Hinweise zum Betrieb

* Die Seite lädt die Daten mit einem Zeitstempel in der Adresse, damit nicht die Zwischenspeicher von GitHub (bis zu 10 Minuten bei Pages, 5 Minuten bei `raw`) veraltete Dateien liefern.
* Nach dem Veröffentlichen braucht GitHub Pages meist 1 bis 2 Minuten, bis die neue Version online ist.
* Wenn sich nach einem Update die Seite nicht ändert: App vom Home-Bildschirm schließen und neu öffnen. Der Service Worker liefert zuerst die gespeicherte Version und holt die neue im Hintergrund.

## Wann gibt es brauchbare Zahlen?

* **Nach ca. 1 Tag:** erste Zahlen, aber noch Zufall. Die Tabelle warnt, solange weniger als 100 Stunden pro Zeile ausgewertet sind.
* **Nach ca. 2 Wochen:** Temperaturfehler pro Modell sind brauchbar.
* **Nach ca. 2–3 Monaten:** auch die Regen-Treffer sagen etwas aus, weil Regen selten ist und viele Regenstunden zusammenkommen müssen.
* **Wind und Niederschlagsmenge** schwanken stark und brauchen am längsten.

Das lässt sich nicht einfach abkürzen, weil die Prognosen von „gestern“ nicht rückwirkend abrufbar sind (Open-Meteo hat zwar ein Archiv, das ist aber
ein anderer Datenweg, siehe „Mögliche Abkürzung“ unten).

---

## So wird gerechnet (ehrlich)

* **Vorlaufzeit** = Zeit zwischen *Abruf* und dem Zeitpunkt, für den die Prognose gilt. Gemeint ist **nicht** die Startzeit des Modelllaufs, die liefert die Schnittstelle nicht.
  Der Modelllauf ist meist 2–5 Stunden älter als der Abruf. Die Reihenfolge der Modelle bleibt davon unberührt.
* Ausgewertet werden die Vorlaufzeiten **ca. 3, 12, 24 und 48 Stunden** (Toleranz ± 2 h). Pro Stunde und Modell zählt die Prognose, deren Vorlaufzeit am nächsten dran ist.
* **Temperatur und Wind:** Messwert genau zur vollen Stunde. **Niederschlag:** Summe der 6 Messungen zu 10 Minuten bis zur vollen Stunde (so rechnet auch Open-Meteo). Fehlt davon eine, zählt die Stunde nicht.
* **„Regen“** = mindestens 0,1 mm in der Stunde, bei Prognose und Messung gleich.
* Zur **Trefferquote**: Weil es meist trocken ist, hat auch ein Modell, das nie Regen vorhersagt, eine hohe Trefferquote. Deshalb stehen **Regenanteil**, **Regen erkannt** und **Fehlalarm** daneben.
* **Nicht ausgewertet:** Bewölkung (die Stationen haben keinen Wolkensensor) und Böen (die Modelle definieren sie unterschiedlich). Beides wird aber mitgespeichert.
* Die Station liegt **nicht** an der Stadtmitte und misst **Rohdaten**. Ein kleiner Teil des Fehlers kommt daher nicht vom Modell, sondern vom Ort (z. B. Wärmeinsel in der Innenstadt). Das trifft alle Modelle gleich, der Vergleich bleibt fair.

## Was (noch) nicht geht

* Kein Push bei Regen, kein persönliches Gefühlt-Profil, kein Morgen-Briefing (kommt später, wenn gewünscht).
* Keine Aussage über Bewölkung, Böen, Schnee oder Gewitter.
* Prognosen über 3 Tage hinaus werden nicht gespeichert und nicht bewertet.

## Wenn etwas schiefgeht

| Problem | Was tun |
|---|---|
| Lauf ist **rot** | Auf den Lauf klicken, dann auf **collect** und den roten Schritt aufklappen. Bereits geholte Daten werden trotzdem gespeichert. |
| Roter Schritt „Make sure the data branch exists“ oder „Save new data“ mit `403` / `Permission denied` | Im Repository **Settings → Actions → General**, ganz unten bei **Workflow permissions** **Read and write permissions** wählen, **Save**. Dann den Lauf nochmal starten. |
| Meldung `Open-Meteo returned no data for model '…'` | Ein Modell wurde eingestellt oder umbenannt (so wie AROME Austria). In `config.json` bei `models` den Namen entfernen oder ersetzen. |
| `HTTP 429` | Zu viele Abrufe. Normalerweise nicht bei uns. Einfach beim nächsten Lauf nochmal. |
| Es laufen keine Läufe mehr | GitHub schaltet geplante Läufe in öffentlichen Repositories ab, wenn 60 Tage lang nichts im Repository passiert. Unter **Actions → Collect weather data** auf **Enable workflow** klicken. Ob die automatischen Daten-Speicherungen als Aktivität zählen, ist mir nicht sicher. |

## Einstellungen ändern (`config.json`)

* `places`: Orte und ihre Stationen (die erste Station ist die Hauptstation).
* `models`: Welche Modelle gesammelt werden.
* `forecast_horizon_hours`: Wie viele Stunden voraus gespeichert wird (54).
* `evaluation`: Vorlaufzeiten, Toleranz und Regenschwelle.

## Für Entwickler

```bash
pip install -r requirements-dev.txt
python -m pytest -q                              # alle Tests, kein Netz nötig
python -m wetter --data-dir data collect         # einmal Daten holen
python -m wetter --data-dir data evaluate        # Auswertung neu berechnen
python -m wetter --data-dir data build --out live   # weather.json pro Ort schreiben
```

Python 3.10 oder neuer, nur Standardbibliothek. Dateiformat: `forecasts/JJJJ-MM.csv`
(`fetched_at, place, model, valid_at, temp_c, precip_mm, wind_kmh, gust_kmh, cloud_pct`) und
`observations/JJJJ-MM.csv` (`observed_at, place, station_id, temp_c, precip_mm, wind_kmh, gust_kmh, humidity_pct, pressure_hpa, sunshine_s, global_w_m2`).
Alle Zeiten sind UTC.

## Mögliche Abkürzung (noch nicht gebaut)

Open-Meteo archiviert vergangene Prognosen (*Historical Forecast API*, je nach Modell ab 2021/2022). Damit könnte man die Trefferquote schon heute
rückwirkend für Monate berechnen, statt Wochen zu warten. Einschränkungen laut Open-Meteo-Doku: Das Archiv enthält von jedem Modelllauf nur die
**ersten Stunden** (zu einer durchgehenden Reihe zusammengesetzt), taugt also für Kurzfrist-Treffer, nicht für „Prognose von vor 24 Stunden“.
Komplette Läufe gäbe es über die separate *Single Runs API* (noch nicht geprüft). Ob das neue C-LAEF-Modell im Archiv steht, habe ich in der Doku nicht gefunden.

## Quellenangaben

Wetterdaten von [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Messwerte und Nowcast: GeoSphere Austria, TAWES und INCA (CC BY 4.0).
