# Statistische und ML-basierte Analyse von Bitcoin-Zeitreihen

Uni-Projekt zur Frage, wie weit sich aus historischen Bitcoin-Kursdaten Muster, Trends oder Prognosen ableiten lassen – und wo statistische Verfahren und Machine Learning an ihre Grenzen stoßen.

> **Forschungsfrage:** In welchem Umfang lassen sich aus historischen Kursdaten Muster, Trends oder Prognosen ableiten – und wo versagen statistische & ML-Methoden?

## Abgrenzung

**Bestandteil des Projekts**

- Datenaufbereitung
- Statistische Zeitreihenanalyse
- Experimentelles Machine Learning
- Kritische Interpretation der Ergebnisse

**Nicht Bestandteil des Projekts**

- Trading-Bot
- Kauf- oder Verkaufsempfehlungen
- Einsatz von Kapital

## Inhalt des Repositories

| Datei / Ordner | Beschreibung |
| --- | --- |
| `project.ipynb` | Haupt-Notebook: Datenaufbereitung, explorative Analyse, Halving- und Sentiment-Analyse, ML-Teil |
| `lab.py` | Hilfsfunktionen zum Laden der Daten (Binance-Kline-API, Fear & Greed Index) |
| `data/btc_1d_2019_2024.csv` | BTC/USDT-Tageskerzen von Binance, 01.01.2019 – 31.12.2024 |
| `data/fear_greed_index.csv` | Crypto Fear & Greed Index (alternative.me), ab Februar 2018 |
| `1_Praesi.ipynb` | Zwischenpräsentation: Motivation, Abgrenzung, Methodik, Stand |
| `2_Praesi.ipynb` | Zweite Präsentation: noch geplante Schritte |
| `Zeitplan.csv` | Zeitplan für die restliche Projektphase |

## Datenquellen

- **Binance API** (`/api/v3/klines`): tägliche OHLCV-Daten für `BTCUSDT` inkl. Anzahl Trades und Quote-Volumen. Abruf über `lab.fetch_binance_klines_raw()`.
- **alternative.me Fear & Greed Index** (`https://api.alternative.me/fng/`): täglicher Stimmungsindex (0 = Extreme Fear, 100 = Extreme Greed). Abruf über `lab.fetch_fear_greed_index()`.

Die BTC-Daten liegen bereits als CSV im Ordner `data/`, sodass das Notebook ohne erneuten API-Abruf läuft. Der Fear & Greed Index wird im Notebook live von der API geladen.

## Vorgehen im Notebook

1. **Datenaufbereitung** – Zeitstempel in UTC-Datetime umwandeln, Datentypen setzen, nach Zeit sortieren, Duplikate entfernen, nicht benötigte Spalten löschen, Log-Renditen berechnen.
2. **Explorative Analyse**
   - Preisniveau (lineare vs. logarithmische Darstellung)
   - Handelsvolumen und Anzahl der Trades (Verteilung, Zeitverlauf, 60-Tage-Z-Score)
   - Handelsaktivität vs. 30-Tage-Volatilität
   - Verteilung der täglichen Log-Returns (schwere Tails, keine Normalverteilung)
3. **Externer Faktor: Halving** – Vergleich von Returns und Volatilität jeweils 180 Tage vor und nach den Halvings 2020 und 2024.
4. **Externer Faktor: Fear & Greed** – Zusammenhang zwischen Marktstimmung, Returns und Volatilität, gruppiert nach Sentiment-Kategorien.
5. **Machine Learning**
   - Ziel: Log-Return des nächsten Tages
   - Features: Return-Lags (1–3 Tage), Volatilität (Lag 1), Fear & Greed (aktuell und Lag 1)
   - Zeitbasierter Train/Test-Split am 01.01.2023
   - Modelle: Lineare Regression und Random Forest
   - Bewertung über MAE und RMSE

## Ergebnisse (Kurzfassung)

- Hohe Handelsaktivität ist eine notwendige, aber keine hinreichende Bedingung für hohe Volatilität; Aktivitätsphasen treten in Clustern auf.
- Die Log-Returns sind stark um null konzentriert und haben schwere Tails.
- Die Halvings 2020 und 2024 zeigen kein einheitliches Muster bei Returns und Volatilität.
- Extreme Marktstimmungen gehen häufig mit erhöhter Volatilität einher; ein stabiler linearer Zusammenhang zu den Returns ist aber nicht erkennbar.
- Beide ML-Modelle liegen nahezu gleichauf (lineare Regression: MAE ≈ 0,0179, RMSE ≈ 0,0255; Random Forest: MAE ≈ 0,0180, RMSE ≈ 0,0257). Kurzfristige Bitcoin-Returns lassen sich mit diesen Features nicht zuverlässig vorhersagen.

## Installation und Ausführung

Voraussetzung: Python 3.10 oder neuer.

```bash
git clone https://github.com/NoShare16/BitcoinAnalyseUni.git
cd BitcoinAnalyseUni

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install pandas numpy matplotlib scikit-learn requests jupyter
jupyter notebook project.ipynb
```

Für den Fear-&-Greed-Teil wird eine Internetverbindung benötigt.

## Zeitplan

| Zeitraum | Geplantes Vorgehen |
| --- | --- |
| 17.02. – 01.03. | Mehr im ML-Teil experimentieren und Vergleiche bewerten |
| 02.03. – 15.03. | Schriftliche Ausarbeitung der Grundlagen erweitern |
| 16.03. – 27.03. | Den gesamten Prozess ordentlich textuell erfassen |
| 28.03. – 31.03. | Feinschliff |
| Optional | Trades simulieren und neue Statistiken auswerten (nicht Teil der Aufgabe) |

## Hinweis

Dieses Projekt dient ausschließlich wissenschaftlichen Zwecken im Rahmen des Studiums und stellt keine Anlageberatung dar.
