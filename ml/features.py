

import pandas as pd
import numpy as np
import mysql.connector
import os

from dotenv import load_dotenv
load_dotenv()

HOST     = os.environ.get("MYSQL_HOST", "127.0.0.1")
PORT     = int(os.environ.get("MYSQL_PORT", 3306))
USER     = os.environ.get("MYSQL_USER", "root")
PASSWORD = os.environ.get("SQLPASSWORD")
DATABASE = os.environ.get("MYSQL_DATABASE", "port_congestion")

OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
os.makedirs(OUT, exist_ok=True)



def load_mart():
    
    conn = mysql.connector.connect(
        host=HOST, port=PORT, user=USER,
        password=PASSWORD, database=DATABASE
    )

    query = """
        SELECT
            m.port_id,
            m.date_id,
            m.avg_wait_hrs,
            m.avg_turnaround_hrs,
            m.total_vessel_calls,
            m.queue_len,
            m.storm_flag,
            m.avg_wave_height_m,
            m.congestion_index,
            p.port_type,
            p.region_name,
            p.base_congestion,
            d.month,
            d.quarter,
            d.is_weekend,
            d.is_q4,
            d.season
        FROM mart_port_daily m
        JOIN dim_port p ON m.port_id = p.port_id
        JOIN dim_date d ON m.date_id = d.date_id
        ORDER BY m.port_id, m.date_id
    """

    df = pd.read_sql(query, conn)
    conn.close()
    print(f"Loaded mart_port_daily: {len(df):,} rows")
    return df



def build_features(df):
    

    df = df.copy()
    df['date_id'] = pd.to_datetime(df['date_id'])
    df = df.sort_values(['port_id', 'date_id']).reset_index(drop=True)


    df['wait_hrs_lag_1d']  = df.groupby('port_id')['avg_wait_hrs'].shift(1)
    df['wait_hrs_lag_7d']  = df.groupby('port_id')['avg_wait_hrs'].shift(7)
    df['wait_hrs_lag_14d'] = df.groupby('port_id')['avg_wait_hrs'].shift(14)

    df['calls_lag_1d'] = df.groupby('port_id')['total_vessel_calls'].shift(1)
    df['calls_lag_7d'] = df.groupby('port_id')['total_vessel_calls'].shift(7)

    df['wave_lag_1d']  = df.groupby('port_id')['avg_wave_height_m'].shift(1)
    df['storm_lag_1d'] = df.groupby('port_id')['storm_flag'].shift(1)


    df['rolling_avg_wait_7d'] = (
        df.groupby('port_id')['avg_wait_hrs']
        .transform(lambda x: x.shift(1).rolling(7, min_periods=1).mean())
    )

    df['rolling_avg_wait_14d'] = (
        df.groupby('port_id')['avg_wait_hrs']
        .transform(lambda x: x.shift(1).rolling(14, min_periods=1).mean())
    )

    df['rolling_avg_calls_7d'] = (
        df.groupby('port_id')['total_vessel_calls']
        .transform(lambda x: x.shift(1).rolling(7, min_periods=1).mean())
    )

    df['rolling_max_wave_7d'] = (
        df.groupby('port_id')['avg_wave_height_m']
        .transform(lambda x: x.shift(1).rolling(7, min_periods=1).max())
    )

    df['wait_trend'] = df['rolling_avg_wait_7d'] - df['rolling_avg_wait_14d']



    df['port_type_enc'] = df['port_type'].map({
        'Container': 0, 'Bulk': 1, 'Tanker': 2
    })

    df['season_enc'] = df['season'].map({
        'normal': 0, 'monsoon': 1,
        'pre_monsoon_cyclone': 2, 'post_monsoon_cyclone': 3
    })

    df['region_enc'] = df['region_name'].map({
        'West': 0, 'East': 1, 'South': 2
    })



    df['wait_next_1d'] = df.groupby('port_id')['avg_wait_hrs'].shift(-1)
    df['wait_next_2d'] = df.groupby('port_id')['avg_wait_hrs'].shift(-2)
    df['wait_next_3d'] = df.groupby('port_id')['avg_wait_hrs'].shift(-3)

    df['target_avg_wait_hrs_next_3d'] = (
        df[['wait_next_1d', 'wait_next_2d', 'wait_next_3d']].mean(axis=1)
    )

    # Congestion alert: 1 if predicted wait > 30 hours
    df['target_congestion_alert_flag'] = (
        (df['target_avg_wait_hrs_next_3d'] > 30).astype(int)
    )

    
    df = df.drop(columns=['wait_next_1d', 'wait_next_2d', 'wait_next_3d'])

    return df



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
    # Current day signals
    'avg_wave_height_m', 'storm_flag', 'congestion_index',
    'total_vessel_calls', 'queue_len',
    # Port characteristics
    'base_congestion', 'port_type_enc', 'region_enc',
    # Calendar
    'month', 'quarter', 'is_weekend', 'is_q4', 'season_enc',
]

TARGET_COLS = [
    'target_avg_wait_hrs_next_3d',
    'target_congestion_alert_flag',
]

def main():
    print("Loading mart data...")
    df = load_mart()

    print("Building features...")
    df = build_features(df)

    
    df = df.dropna(subset=TARGET_COLS + ['wait_hrs_lag_14d'])
    print(f"Rows after dropping NaN: {len(df):,}")

    
    out_path = os.path.join(OUT, 'features.csv')
    df.to_csv(out_path, index=False)
    print(f"\n✅ Feature matrix saved: {out_path}")

    # Print summary
    print(f"\nFeature columns: {len(FEATURE_COLS)}")
    print(f"Target columns:  {len(TARGET_COLS)}")
    print(f"Total rows:      {len(df):,}")
    print(f"\nTarget distribution:")
    print(f"  avg wait next 3d: mean={df['target_avg_wait_hrs_next_3d'].mean():.1f}h  "
          f"min={df['target_avg_wait_hrs_next_3d'].min():.1f}h  "
          f"max={df['target_avg_wait_hrs_next_3d'].max():.1f}h")
    print(f"  congestion alerts: {df['target_congestion_alert_flag'].sum():,} positive "
          f"({df['target_congestion_alert_flag'].mean()*100:.1f}%)")

if __name__ == "__main__":
    main()