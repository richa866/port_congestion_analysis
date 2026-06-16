

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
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
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'xgb_model.pkl')


FEATURE_COLS = [
    'wait_hrs_lag_1d', 'wait_hrs_lag_7d', 'wait_hrs_lag_14d',
    'calls_lag_1d', 'calls_lag_7d',
    'wave_lag_1d', 'storm_lag_1d',
    'rolling_avg_wait_7d', 'rolling_avg_wait_14d',
    'rolling_avg_calls_7d', 'rolling_max_wave_7d',
    'wait_trend',
    'avg_wave_height_m', 'storm_flag', 'congestion_index',
    'total_vessel_calls', 'queue_len',
    'base_congestion', 'port_type_enc', 'region_enc',
    'month', 'quarter', 'is_weekend', 'is_q4', 'season_enc',
]

TARGET_COL = 'target_avg_wait_hrs_next_3d'


#  LOAD AND SPLIT - tie based


def load_and_split():
    df = pd.read_csv(DATA_PATH)
    df['date_id'] = pd.to_datetime(df['date_id'])

    # Time based split — train on everything before 2024, test on 2024
    train = df[df['date_id'] < '2024-01-01']
    test  = df[df['date_id'] >= '2024-01-01']

    X_train = train[FEATURE_COLS]
    y_train = train[TARGET_COL]
    X_test  = test[FEATURE_COLS]
    y_test  = test[TARGET_COL]

    print(f"Train size: {len(X_train):,} rows  ({train['date_id'].min().date()} to {train['date_id'].max().date()})")
    print(f"Test size:  {len(X_test):,} rows  ({test['date_id'].min().date()} to {test['date_id'].max().date()})")

    return X_train, y_train, X_test, y_test, test


# TRAIN


def train_model(X_train, y_train, X_test, y_test):
    model = xgb.XGBRegressor(
        n_estimators  = 300,
        max_depth     = 6,
        learning_rate = 0.05,
        subsample     = 0.8,
        colsample_bytree = 0.8,
        random_state  = 42,
        verbosity     = 0,
    )

    model.fit(
        X_train, y_train,
        eval_set     = [(X_test, y_test)],
        verbose      = 50,   # print progress every 50 trees
    )

    return model


# EVALUATE


def evaluate(model, X_test, y_test):
    preds = model.predict(X_test)

    mae  = mean_absolute_error(y_test, preds)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    r2   = r2_score(y_test, preds)

    print(f"\n── Model Evaluation ──")
    print(f"  MAE  (avg error in hours): {mae:.2f} hrs")
    print(f"  RMSE (penalises big errors): {rmse:.2f} hrs")
    print(f"  R²   (variance explained):  {r2:.3f}")

    # Feature importance — which features matter most
    importance = pd.DataFrame({
        'feature':   FEATURE_COLS,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)

    print(f"\n── Top 10 Most Important Features ──")
    print(importance.head(10).to_string(index=False))

    return preds


#  WRITE PREDICTIONS BACK TO MYSQL


def write_predictions(test_df, preds):
    conn   = mysql.connector.connect(
        host=HOST, port=PORT, user=USER,
        password=PASSWORD, database=DATABASE
    )
    cursor = conn.cursor()

    update_sql = """
        UPDATE mart_port_daily
        SET target_avg_wait_hrs_next_3d = %s
        WHERE port_id = %s AND date_id = %s
    """

    rows = []
    for i, (_, row) in enumerate(test_df.iterrows()):
        rows.append((
            round(float(preds[i]), 2),
            row['port_id'],
            str(row['date_id'].date())
        ))

    cursor.executemany(update_sql, rows)
    conn.commit()
    cursor.close()
    conn.close()
    print(f"\n✅ Written {len(rows):,} predictions to mart_port_daily")

# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    print("Loading and splitting data...")
    X_train, y_train, X_test, y_test, test_df = load_and_split()

    print("\nTraining XGBoost model...")
    model = train_model(X_train, y_train, X_test, y_test)

    print("\nEvaluating model...")
    preds = evaluate(model, X_test, y_test)

    print("\nSaving model...")
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)
    print(f"  Model saved to {MODEL_PATH}")

    print("\nWriting predictions to MySQL...")
    write_predictions(test_df, preds)

    print("\n✅ XGBoost training complete.")

if __name__ == "__main__":
    main()