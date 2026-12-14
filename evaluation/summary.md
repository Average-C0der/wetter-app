# Modell-Trefferquote

Stand: 2026-12-14T10:59:51Z (UTC)
Ausgewertete Stunden: 2026-12-14T00:00:00Z bis 2026-12-14T10:00:00Z

Fehler = Prognose minus Messung. **MAE** = mittlerer Betrag des Fehlers (kleiner ist besser), **Bias** = mittlerer Fehler mit Vorzeichen (positiv = Modell zu warm / zu nass). "Regen" = mindestens 0.1 mm in der Stunde. **Treffer** = Anteil der Stunden mit richtigem Ja/Nein. Wichtig: Weil es meist trocken ist, liegt auch ein Modell, das nie Regen sagt, schon bei ca. "1 − Regenanteil"; vergleiche deshalb mit der Spalte **Regenanteil**.

Vorlaufzeit = Zeit zwischen Abruf und Gültigkeitszeitpunkt der Prognose.

## Wien

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.68 °C | -0.68 °C | 75 % | 25 % | 100 % | 50 % | 0.07 mm | 5.3 km/h | 4 |
| geosphere_claef_austria | 0.73 °C | -0.73 °C | 75 % | 25 % | 0 % | – | 0.10 mm | 4.4 km/h | 4 |
| icon_d2 | 1.12 °C | -1.12 °C | 100 % | 25 % | 100 % | 0 % | 0.03 mm | 6.4 km/h | 4 |
| ecmwf_ifs | 2.10 °C | -2.10 °C | 75 % | 25 % | 100 % | 50 % | 0.07 mm | 4.2 km/h | 4 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.35 °C | +0.15 °C | 100 % | 100 % | 100 % | 0 % | 1.00 mm | 2.3 km/h | 2 |
| geosphere_claef_austria | 0.45 °C | -0.35 °C | 100 % | 100 % | 100 % | 0 % | 0.50 mm | 1.6 km/h | 2 |
| icon_d2 | 0.60 °C | +0.60 °C | 100 % | 100 % | 100 % | 0 % | 1.20 mm | 2.5 km/h | 2 |
| ecmwf_ifs | 1.90 °C | -1.90 °C | 100 % | 100 % | 100 % | 0 % | 0.85 mm | 1.8 km/h | 2 |

## Salzburg

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_d2 | 0.30 °C | +0.20 °C | 75 % | 75 % | 100 % | 25 % | 0.20 mm | 2.7 km/h | 4 |
| icon_eu | 0.40 °C | -0.35 °C | 50 % | 75 % | 67 % | 33 % | 0.12 mm | 6.8 km/h | 4 |
| geosphere_claef_austria | 0.47 °C | -0.47 °C | 50 % | 75 % | 33 % | 0 % | 0.20 mm | 8.1 km/h | 4 |
| ecmwf_ifs | 2.45 °C | -2.45 °C | 75 % | 75 % | 100 % | 25 % | 0.30 mm | 2.0 km/h | 4 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| geosphere_claef_austria | 0.55 °C | +0.15 °C | 100 % | 100 % | 100 % | 0 % | 1.15 mm | 9.9 km/h | 2 |
| icon_eu | 0.60 °C | -0.40 °C | 100 % | 100 % | 100 % | 0 % | 1.10 mm | 1.8 km/h | 2 |
| icon_d2 | 0.65 °C | +0.35 °C | 100 % | 100 % | 100 % | 0 % | 0.90 mm | 0.9 km/h | 2 |
| ecmwf_ifs | 1.70 °C | -1.70 °C | 100 % | 100 % | 100 % | 0 % | 0.95 mm | 2.1 km/h | 2 |

## Beide Orte zusammen

### Vorlaufzeit ca. 3 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.54 °C | -0.51 °C | 62 % | 50 % | 75 % | 40 % | 0.10 mm | 6.1 km/h | 8 |
| geosphere_claef_austria | 0.60 °C | -0.60 °C | 62 % | 50 % | 25 % | 0 % | 0.15 mm | 6.2 km/h | 8 |
| icon_d2 | 0.71 °C | -0.46 °C | 88 % | 50 % | 100 % | 20 % | 0.11 mm | 4.5 km/h | 8 |
| ecmwf_ifs | 2.27 °C | -2.27 °C | 75 % | 50 % | 100 % | 33 % | 0.19 mm | 3.1 km/h | 8 |

### Vorlaufzeit ca. 12 h (noch wenig Daten, Zahlen sind unsicher)

| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |
|---|---|---|---|---|---|---|---|---|---|
| icon_eu | 0.48 °C | -0.12 °C | 100 % | 100 % | 100 % | 0 % | 1.05 mm | 2.0 km/h | 4 |
| geosphere_claef_austria | 0.50 °C | -0.10 °C | 100 % | 100 % | 100 % | 0 % | 0.82 mm | 5.8 km/h | 4 |
| icon_d2 | 0.62 °C | +0.48 °C | 100 % | 100 % | 100 % | 0 % | 1.05 mm | 1.7 km/h | 4 |
| ecmwf_ifs | 1.80 °C | -1.80 °C | 100 % | 100 % | 100 % | 0 % | 0.90 mm | 2.0 km/h | 4 |

---
Datenquellen: Prognosen von Open-Meteo.com (CC BY 4.0); Messwerte von GeoSphere Austria, TAWES-Rohdaten (CC BY 4.0, ungeprüft).
