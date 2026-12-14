# Modell-Trefferquote

Stand: 2026-12-14T14:34:58Z (UTC)
Ausgewertete Stunden: 2026-12-14T00:00:00Z bis 2026-12-14T14:00:00Z

Fehler = Prognose minus Messung. **MAE** = mittlerer Betrag des Fehlers (kleiner ist besser), **Bias** = mittlerer Fehler mit Vorzeichen (positiv = Modell zu warm / zu nass). "Regen" = mindestens 0.1 mm in der Stunde. **Treffer** = Anteil der Stunden mit richtigem Ja/Nein. Wichtig: Weil es meist trocken ist, liegt auch ein Modell, das nie Regen sagt, schon bei ca. "1 − Regenanteil"; vergleiche deshalb mit der Spalte **Regenanteil**.

Vorlaufzeit = Zeit zwischen Abruf und Gültigkeitszeitpunkt der Prognose.

## Wien

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.64 °C | -0.13 °C | 86 % | 57 % | 100 % | 20 % | 0.23 mm | 3.6 km/h | 7 |
| geosphere_claef_austria | 0.80 °C | -0.03 °C | 86 % | 57 % | 75 % | 0 % | 0.27 mm | 4.0 km/h | 7 |
| ecmwf_ifs | 1.41 °C | -1.41 °C | 86 % | 57 % | 100 % | 20 % | 0.31 mm | 3.2 km/h | 7 |
| icon_d2 | 1.60 °C | +0.31 °C | 100 % | 57 % | 100 % | 0 % | 0.20 mm | 4.4 km/h | 7 |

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
| icon_eu | 0.30 °C | -0.13 °C | 71 % | 86 % | 83 % | 17 % | 0.33 mm | 5.4 km/h | 7 |
| geosphere_claef_austria | 0.46 °C | -0.09 °C | 71 % | 86 % | 67 % | 0 % | 0.24 mm | 7.9 km/h | 7 |
| icon_d2 | 0.47 °C | +0.41 °C | 86 % | 86 % | 100 % | 14 % | 0.24 mm | 4.2 km/h | 7 |
| ecmwf_ifs | 2.06 °C | -2.06 °C | 86 % | 86 % | 100 % | 14 % | 0.34 mm | 1.8 km/h | 7 |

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
| icon_eu | 0.47 °C | -0.13 °C | 79 % | 71 % | 90 % | 18 % | 0.28 mm | 4.5 km/h | 14 |
| geosphere_claef_austria | 0.63 °C | -0.06 °C | 79 % | 71 % | 70 % | 0 % | 0.26 mm | 5.9 km/h | 14 |
| icon_d2 | 1.04 °C | +0.36 °C | 93 % | 71 % | 100 % | 9 % | 0.22 mm | 4.3 km/h | 14 |
| ecmwf_ifs | 1.74 °C | -1.74 °C | 86 % | 71 % | 100 % | 17 % | 0.33 mm | 2.5 km/h | 14 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| geosphere_claef_austria | 0.41 °C | +0.11 °C | 100 % | 100 % | 100 % | 0 % | 0.68 mm | 6.6 km/h | 8 |
| icon_eu | 0.71 °C | +0.34 °C | 100 % | 100 % | 100 % | 0 % | 0.76 mm | 2.1 km/h | 8 |
| icon_d2 | 0.93 °C | +0.85 °C | 100 % | 100 % | 100 % | 0 % | 0.72 mm | 3.3 km/h | 8 |
| ecmwf_ifs | 1.47 °C | -1.47 °C | 100 % | 100 % | 100 % | 0 % | 0.60 mm | 1.5 km/h | 8 |

---
Datenquellen: Prognosen von Open-Meteo.com (CC BY 4.0); Messwerte von GeoSphere Austria, TAWES-Rohdaten (CC BY 4.0, ungeprüft).
