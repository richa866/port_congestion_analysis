# Port Congestion & Maritime Trade Shock Predictor

A system that predicts port congestion, shipment delays, and freight rate shocks across 12 Indian major ports — built end-to-end from data generation to a live Tableau dashboard.

---

## What It Does

- Predicts average ship wait time at a port in the next 3 days
- Raises congestion alerts when disruption is likely
- Detects anomalous port days using unsupervised ML
- Visualises everything in a control tower style dashboard

---

## The 5 Layers

```
Layer 1 → Synthetic data generator calibrated to real BPS 2024-25 statistics
Layer 2 → MySQL database with star schema (9 tables)
Layer 3 → dbt transformation pipeline (staging + mart models)
Layer 4 → ML models (XGBoost, CatBoost, IsolationForest)
Layer 5 → Tableau dashboard
```

---

## Key Numbers

- 12 Indian major ports (JNPT, Mundra, Chennai, Vizag and more)
- 35,679 port call records across 3 years (2022–2024)
- Synthetic data calibrated to real avg wait time of 23.55 hrs (BPS 2024-25)
- XGBoost MAE = 4.87 hrs
- CatBoost ROC-AUC = 0.843, Recall = 0.79
- 649 anomalous port days detected

---

## Stack

`Python` → `MySQL` → `dbt` → `XGBoost / CatBoost / IsolationForest` → `Tableau`

---

## Data

Version 1 uses synthetic data calibrated to BPS 2024-25 government statistics.

Version 2 will bring in real data:
- Open-Meteo Marine API for weather
- UN Comtrade for trade flow features
- Freightos Baltic Index for freight rates

---

