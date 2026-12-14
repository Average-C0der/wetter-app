# Modell-Trefferquote

Stand: 2026-12-14T15:32:00Z (UTC)
Ausgewertete Stunden: 2026-12-14T00:00:00Z bis 2026-12-14T15:00:00Z

Fehler = Prognose minus Messung. **MAE** = mittlerer Betrag des Fehlers (kleiner ist besser), **Bias** = mittlerer Fehler mit Vorzeichen (positiv = Modell zu warm / zu nass). "Regen" = mindestens 0.1 mm in der Stunde. **Treffer** = Anteil der Stunden mit richtigem Ja/Nein. Wichtig: Weil es meist trocken ist, liegt auch ein Modell, das nie Regen sagt, schon bei ca. "1 − Regenanteil"; vergleiche deshalb mit der Spalte **Regenanteil**.

Vorlaufzeit = Zeit zwischen Abruf und Gültigkeitszeitpunkt der Prognose.

## Wien

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.60 °C | -0.07 °C | 88 % | 62 % | 100 % | 17 % | 0.30 mm | 3.3 km/h | 8 |
| geosphere_claef_austria | 0.79 °C | +0.06 °C | 88 % | 62 % | 80 % | 0 % | 0.35 mm | 3.8 km/h | 8 |
| ecmwf_ifs | 1.30 °C | -1.30 °C | 75 % | 62 % | 80 % | 20 % | 0.41 mm | 2.8 km/h | 8 |
| icon_d2 | 1.49 °C | +0.36 °C | 100 % | 62 % | 100 % | 0 % | 0.25 mm | 4.2 km/h | 8 |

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
| icon_eu | 0.27 °C | -0.10 °C | 75 % | 88 % | 86 % | 14 % | 0.36 mm | 5.4 km/h | 8 |
| geosphere_claef_austria | 0.46 °C | -0.01 °C | 75 % | 88 % | 71 % | 0 % | 0.23 mm | 8.4 km/h | 8 |
| icon_d2 | 0.46 °C | +0.41 °C | 88 % | 88 % | 100 % | 12 % | 0.29 mm | 4.3 km/h | 8 |
| ecmwf_ifs | 1.95 °C | -1.95 °C | 88 % | 88 % | 100 % | 12 % | 0.36 mm | 2.1 km/h | 8 |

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
| icon_eu | 0.44 °C | -0.09 °C | 81 % | 75 % | 92 % | 15 % | 0.33 mm | 4.4 km/h | 16 |
| geosphere_claef_austria | 0.62 °C | +0.03 °C | 81 % | 75 % | 75 % | 0 % | 0.29 mm | 6.1 km/h | 16 |
| icon_d2 | 0.97 °C | +0.39 °C | 94 % | 75 % | 100 % | 8 % | 0.27 mm | 4.3 km/h | 16 |
| ecmwf_ifs | 1.62 °C | -1.62 °C | 81 % | 75 % | 92 % | 15 % | 0.39 mm | 2.5 km/h | 16 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| geosphere_claef_austria | 0.41 °C | +0.11 °C | 100 % | 100 % | 100 % | 0 % | 0.68 mm | 6.6 km/h | 8 |
| icon_eu | 0.71 °C | +0.34 °C | 100 % | 100 % | 100 % | 0 % | 0.76 mm | 2.1 km/h | 8 |
| icon_d2 | 0.93 °C | +0.85 °C | 100 % | 100 % | 100 % | 0 % | 0.72 mm | 3.3 km/h | 8 |
| ecmwf_ifs | 1.47 °C | -1.47 °C | 100 % | 100 % | 100 % | 0 % | 0.60 mm | 1.5 km/h | 8 |

---
Datenquellen: Prognosen von Open-Meteo.com (CC BY 4.0); Messwerte von GeoSphere Austria, TAWES-Rohdaten (CC BY 4.0, ungeprüft).
