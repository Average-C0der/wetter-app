# Modell-Trefferquote

Stand: 2026-12-14T13:46:13Z (UTC)
Ausgewertete Stunden: 2026-12-14T00:00:00Z bis 2026-12-14T13:00:00Z

Fehler = Prognose minus Messung. **MAE** = mittlerer Betrag des Fehlers (kleiner ist besser), **Bias** = mittlerer Fehler mit Vorzeichen (positiv = Modell zu warm / zu nass). "Regen" = mindestens 0.1 mm in der Stunde. **Treffer** = Anteil der Stunden mit richtigem Ja/Nein. Wichtig: Weil es meist trocken ist, liegt auch ein Modell, das nie Regen sagt, schon bei ca. "1 − Regenanteil"; vergleiche deshalb mit der Spalte **Regenanteil**.

Vorlaufzeit = Zeit zwischen Abruf und Gültigkeitszeitpunkt der Prognose.

## Wien

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.68 °C | -0.22 °C | 83 % | 50 % | 100 % | 25 % | 0.17 mm | 4.0 km/h | 6 |
| geosphere_claef_austria | 0.80 °C | -0.17 °C | 83 % | 50 % | 67 % | 0 % | 0.22 mm | 4.3 km/h | 6 |
| icon_d2 | 1.53 °C | +0.03 °C | 100 % | 50 % | 100 % | 0 % | 0.13 mm | 4.9 km/h | 6 |
| ecmwf_ifs | 1.60 °C | -1.60 °C | 83 % | 50 % | 100 % | 25 % | 0.22 mm | 3.6 km/h | 6 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| geosphere_claef_austria | 0.47 °C | +0.07 °C | 100 % | 100 % | 100 % | 0 % | 0.47 mm | 2.4 km/h | 4 |
| icon_d2 | 1.05 °C | +1.05 °C | 100 % | 100 % | 100 % | 0 % | 0.90 mm | 3.3 km/h | 4 |
| icon_eu | 1.05 °C | +0.95 °C | 100 % | 100 % | 100 % | 0 % | 0.85 mm | 1.5 km/h | 4 |
| ecmwf_ifs | 1.25 °C | -1.25 °C | 100 % | 100 % | 100 % | 0 % | 0.60 mm | 1.4 km/h | 4 |

## Salzburg

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.28 °C | -0.22 °C | 67 % | 83 % | 80 % | 20 % | 0.18 mm | 5.4 km/h | 6 |
| geosphere_claef_austria | 0.48 °C | -0.15 °C | 67 % | 83 % | 60 % | 0 % | 0.17 mm | 8.3 km/h | 6 |
| icon_d2 | 0.48 °C | +0.42 °C | 83 % | 83 % | 100 % | 17 % | 0.17 mm | 4.4 km/h | 6 |
| ecmwf_ifs | 2.13 °C | -2.13 °C | 83 % | 83 % | 100 % | 17 % | 0.27 mm | 1.6 km/h | 6 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| geosphere_claef_austria | 0.35 °C | +0.15 °C | 100 % | 100 % | 100 % | 0 % | 0.88 mm | 10.8 km/h | 4 |
| icon_eu | 0.38 °C | -0.28 °C | 100 % | 100 % | 100 % | 0 % | 0.68 mm | 2.7 km/h | 4 |
| icon_d2 | 0.80 °C | +0.65 °C | 100 % | 100 % | 100 % | 0 % | 0.55 mm | 3.3 km/h | 4 |
| ecmwf_ifs | 1.70 °C | -1.70 °C | 100 % | 100 % | 100 % | 0 % | 0.60 mm | 1.6 km/h | 4 |

## Beide Orte zusammen

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.48 °C | -0.22 °C | 75 % | 67 % | 88 % | 22 % | 0.17 mm | 4.7 km/h | 12 |
| geosphere_claef_austria | 0.64 °C | -0.16 °C | 75 % | 67 % | 62 % | 0 % | 0.19 mm | 6.3 km/h | 12 |
| icon_d2 | 1.01 °C | +0.23 °C | 92 % | 67 % | 100 % | 11 % | 0.15 mm | 4.7 km/h | 12 |
| ecmwf_ifs | 1.87 °C | -1.87 °C | 83 % | 67 % | 100 % | 20 % | 0.24 mm | 2.6 km/h | 12 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| geosphere_claef_austria | 0.41 °C | +0.11 °C | 100 % | 100 % | 100 % | 0 % | 0.68 mm | 6.6 km/h | 8 |
| icon_eu | 0.71 °C | +0.34 °C | 100 % | 100 % | 100 % | 0 % | 0.76 mm | 2.1 km/h | 8 |
| icon_d2 | 0.93 °C | +0.85 °C | 100 % | 100 % | 100 % | 0 % | 0.72 mm | 3.3 km/h | 8 |
| ecmwf_ifs | 1.47 °C | -1.47 °C | 100 % | 100 % | 100 % | 0 % | 0.60 mm | 1.5 km/h | 8 |

---
Datenquellen: Prognosen von Open-Meteo.com (CC BY 4.0); Messwerte von GeoSphere Austria, TAWES-Rohdaten (CC BY 4.0, ungeprüft).
