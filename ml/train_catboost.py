"""
train_catboost.py
------------------
Trains a CatBoost Classifier to predict target_congestion_alert_flag.
Uses the same feature matrix as XGBoost.
CatBoost handles categorical features natively — no manual encoding needed.
Writes predictions back to mart_port_daily.
"""

import pandas as pd
import numpy as np
from catboost import CatBoostClassifier
from sklearn.metrics import (
    classification_report, confusion_matrix,
    roc_auc_score, accuracy_score
)
import mysql.connector
import pickle
import os
from dotenv import load_dotenv

load_dotenv()

HOST     = os.environ.get("MYSQL_HOST", "127.0.0.1")
PORT     = int(os.environ.get("MYSQL_PORT", 3306))
USER     = os.environ.get("MYSQL_USER", "root")
PASSWORD = os.environ.get("SQLPASSWORD")
DATABASE = os.environ.get("MYSQL_DATABASE", "port_congestion")


DATA_PATH  = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'features.csv')
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'catboost_model.pkl')



FEATURE_COLS = [
    # Lag features
    'wait_hrs_lag_1d', 'wait_hrs_lag_7d', 'wait_hrs_lag_14d',
    'calls_lag_1d', 'calls_lag_7d',
    'wave_lag_1d', 'storm_lag_1d',
    # Rolling features
    'rolling_avg_wait_7d', 'rolling_avg_wait_14d',
    'rolling_avg_calls_7d', 'rolling_max_wave_7d',
    # Trend
    'wait_trend',
    # Current signals
    'avg_wave_height_m', 'storm_flag', 'congestion_index',
    'total_vessel_calls', 'queue_len',
    # Port characteristics — raw categories for CatBoost
    'base_congestion', 'port_type', 'region_name',
    # Calendar — raw categories for CatBoost
    'month', 'quarter', 'is_weekend', 'is_q4', 'season',
]

#  categorical columns
CAT_FEATURES = ['port_type', 'region_name', 'season']

TARGET_COL = 'target_congestion_alert_flag'


# LOAD AND SPLIT


def load_and_split():
    df = pd.read_csv(DATA_PATH)
    df['date_id'] = pd.to_datetime(df['date_id'])

    
    for col in CAT_FEATURES:
        df[col] = df[col].fillna('unknown')

    train = df[df['date_id'] < '2024-01-01']
    test  = df[df['date_id'] >= '2024-01-01']

    X_train = train[FEATURE_COLS]
    y_train = train[TARGET_COL]
    X_test  = test[FEATURE_COLS]
    y_test  = test[TARGET_COL]

    print(f"Train size: {len(X_train):,} rows")
    print(f"Test size:  {len(X_test):,} rows")
    print(f"Positive class (congestion alerts) in train: {y_train.sum():,} ({y_train.mean()*100:.1f}%)")
    print(f"Positive class (congestion alerts) in test:  {y_test.sum():,} ({y_test.mean()*100:.1f}%)")

    return X_train, y_train, X_test, y_test, test


#TRAIN



def train_model(X_train, y_train, X_test, y_test):
    
    pos_rate = y_train.mean()
    neg_weight = 1.0
    pos_weight = (1 - pos_rate) / pos_rate  

    model = CatBoostClassifier(
        iterations    = 300,
        depth         = 6,
        learning_rate = 0.05,
        cat_features  = CAT_FEATURES,
        class_weights = [neg_weight, pos_weight],
        random_seed   = 42,
        verbose       = 50,
    )

    model.fit(
        X_train, y_train,
        eval_set = (X_test, y_test),
    )

    return model


# STEP 3 — EVALUATE


def evaluate(model, X_test, y_test):
    preds      = model.predict(X_test)
    preds_prob = model.predict_proba(X_test)[:, 1]

    print(f"\n── Model Evaluation ──")
    print(f"  Accuracy:  {accuracy_score(y_test, preds):.3f}")
    print(f"  ROC-AUC:   {roc_auc_score(y_test, preds_prob):.3f}")
    print(f"\n── Classification Report ──")
    print(classification_report(y_test, preds, target_names=['Normal', 'Congestion Alert']))

    print(f"\n── Confusion Matrix ──")
    cm = confusion_matrix(y_test, preds)
    print(f"  True Negatives  (correctly said normal):  {cm[0][0]:,}")
    print(f"  False Positives (false alarms):           {cm[0][1]:,}")
    print(f"  False Negatives (missed alerts):          {cm[1][0]:,}")
    print(f"  True Positives  (correctly caught alerts):{cm[1][1]:,}")

    
    importance = pd.DataFrame({
        'feature':    FEATURE_COLS,
        'importance': model.get_feature_importance()
    }).sort_values('importance', ascending=False)

    print(f"\n── Top 10 Most Important Features ──")
    print(importance.head(10).to_string(index=False))

    return preds, preds_prob



def write_predictions(test_df, preds):
    conn   = mysql.connector.connect(
        host=HOST, port=PORT, user=USER,
        password=PASSWORD, database=DATABASE
    )
    cursor = conn.cursor()

    update_sql = """
        UPDATE mart_port_daily
        SET target_congestion_alert_flag = %s
        WHERE port_id = %s AND date_id = %s
    """

    rows = []
    for i, (_, row) in enumerate(test_df.iterrows()):
        rows.append((
            int(preds[i]),
            row['port_id'],
            str(row['date_id'].date())
        ))

    cursor.executemany(update_sql, rows)
    conn.commit()
    cursor.close()
    conn.close()
    print(f"\n✅ Written {len(rows):,} alert predictions to mart_port_daily")

# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    print("Loading and splitting data...")
    X_train, y_train, X_test, y_test, test_df = load_and_split()

    print("\nTraining CatBoost classifier...")
    model = train_model(X_train, y_train, X_test, y_test)

    print("\nEvaluating model...")
    preds, preds_prob = evaluate(model, X_test, y_test)

    print("\nSaving model...")
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)
    print(f"  Model saved to {MODEL_PATH}")

    print("\nWriting predictions to MySQL...")
    write_predictions(test_df, preds)

    print("\n✅ CatBoost training complete.")

if __name__ == "__main__":
    main()