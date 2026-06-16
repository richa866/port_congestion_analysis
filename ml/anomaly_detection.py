

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()


HOST     = os.environ.get("MYSQL_HOST", "127.0.0.1")
PORT     = int(os.environ.get("MYSQL_PORT", 3306))
USER     = os.environ.get("MYSQL_USER", "root")
PASSWORD = os.environ.get("SQLPASSWORD")
DATABASE = os.environ.get("MYSQL_DATABASE", "port_congestion")

DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'features.csv')
OUT_PATH  = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'anomalies.csv')


ANOMALY_FEATURES = [
    'avg_wave_height_m',
    'storm_flag',
    'total_vessel_calls',
    'avg_wait_hrs',
    'congestion_index',
    'rolling_avg_wait_7d',
    'rolling_avg_calls_7d',
    'wait_trend',
]


def load_data():
    df = pd.read_csv(DATA_PATH)
    df['date_id'] = pd.to_datetime(df['date_id'])
    print(f"Loaded features: {len(df):,} rows")
    return df



# Why StandardScaler before IsolationForest?
# IsolationForest splits features randomly. If wave_height is 0-9
# and total_vessel_calls is 0-15, the model splits them equally often.
# But if one feature has much larger values it would dominate the splits.
# StandardScaler normalizes all features to mean=0, std=1 so each
# feature gets equal opportunity to contribute to anomaly detection.


def detect_anomalies(df):
    X = df[ANOMALY_FEATURES].fillna(0)

    # Scale features
    scaler  = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Fit IsolationForest
    iso = IsolationForest(
        contamination = 0.05,
        n_estimators  = 200,
        random_state  = 42,
    )
    iso.fit(X_scaled)

    # Predict: -1 = anomaly, 1 = normal
    df['anomaly_flag']  = iso.predict(X_scaled)
    df['anomaly_score'] = iso.score_samples(X_scaled)  # more negative = more anomalous

    # Convert to 0/1 flag
    df['anomaly_flag'] = (df['anomaly_flag'] == -1).astype(int)

    return df, iso, scaler



def analyse_anomalies(df):
    anomalies = df[df['anomaly_flag'] == 1]
    normal    = df[df['anomaly_flag'] == 0]

    print(f"\n── Anomaly Detection Results ──")
    print(f"  Total days analysed: {len(df):,}")
    print(f"  Anomalous days:      {len(anomalies):,} ({len(anomalies)/len(df)*100:.1f}%)")
    print(f"  Normal days:         {len(normal):,}")

    print(f"\n── Anomalous Days vs Normal Days ──")
    print(f"  {'Metric':<25} {'Anomalous':>12} {'Normal':>12}")
    print(f"  {'-'*50}")

    for col in ANOMALY_FEATURES:
        a_mean = anomalies[col].mean()
        n_mean = normal[col].mean()
        print(f"  {col:<25} {a_mean:>12.2f} {n_mean:>12.2f}")

    print(f"\n── Top 10 Most Anomalous Port Days ──")
    top = df.nsmallest(10, 'anomaly_score')[
        ['port_id', 'date_id', 'avg_wait_hrs', 'total_vessel_calls',
         'avg_wave_height_m', 'storm_flag', 'anomaly_score']
    ]
    print(top.to_string(index=False))

    # Port breakdown — which ports have most anomalies
    print(f"\n── Anomalies by Port ──")
    port_anomalies = (df.groupby('port_id')['anomaly_flag']
                      .agg(['sum', 'count'])
                      .assign(pct=lambda x: x['sum']/x['count']*100)
                      .sort_values('pct', ascending=False))
    print(port_anomalies.to_string())

    return anomalies



def save_results(df):
    # Save to CSV
    anomaly_cols = ['port_id', 'date_id', 'avg_wait_hrs', 'total_vessel_calls',
                    'avg_wave_height_m', 'storm_flag', 'anomaly_flag', 'anomaly_score']
    df[anomaly_cols].to_csv(OUT_PATH, index=False)
    print(f"\n✅ Anomaly results saved to {OUT_PATH}")

def write_to_mysql(df):
  
    conn   = mysql.connector.connect(
        host=HOST, port=PORT, user=USER,
        password=PASSWORD, database=DATABASE
    )
    cursor = conn.cursor()

    # Add column if it doesn't exist
    try:
        cursor.execute("""
            ALTER TABLE mart_port_daily
            ADD COLUMN anomaly_flag TINYINT DEFAULT 0
        """)
        conn.commit()
        print("  Added anomaly_flag column to mart_port_daily")
    except Exception:
        pass  # Column already exists

    # Write anomaly flags
    update_sql = """
        UPDATE mart_port_daily
        SET anomaly_flag = %s
        WHERE port_id = %s AND date_id = %s
    """

    anomalies = df[df['anomaly_flag'] == 1]
    rows = [
        (1, row['port_id'], str(row['date_id'].date()))
        for _, row in anomalies.iterrows()
    ]

    if rows:
        cursor.executemany(update_sql, rows)
        conn.commit()

    cursor.close()
    conn.close()
    print(f"  Written {len(rows):,} anomaly flags to mart_port_daily")



def main():
    print("Loading data...")
    df = load_data()

    print("\nRunning IsolationForest...")
    df, iso, scaler = detect_anomalies(df)

    print("\nAnalysing anomalies...")
    analyse_anomalies(df)

    print("\nSaving results...")
    save_results(df)

    print("\nWriting to MySQL...")
    write_to_mysql(df)

    print("\n✅ Anomaly detection complete.")

if __name__ == "__main__":
    main()