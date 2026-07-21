"""
load_to_mysql.py
-----------------
Reads all synthetic CSVs and loads them into MySQL.
Uses pure mysql.connector for bulk inserts — no SQLAlchemy.
"""

import pandas as pd
import mysql.connector
import os
from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()

HOST     = os.environ.get("MYSQL_HOST", "127.0.0.1")
PORT     = int(os.environ.get("MYSQL_PORT", 3306))
USER     = os.environ.get("MYSQL_USER", "root")
PASSWORD = os.environ.get("SQLPASSWORD")
DATABASE = os.environ.get("MYSQL_DATABASE", "port_congestion")

# Path to synthetic CSVs
DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'synthetic')



def get_connection():
    return mysql.connector.connect(
        host=HOST, port=PORT, user=USER,
        password=PASSWORD, database=DATABASE
    )

def load_csv(filename):
    path = os.path.join(DATA_PATH, filename)
    df   = pd.read_csv(path)
    print(f"  Read {filename}: {len(df):,} rows")
    return df

def push_to_mysql(df, table_name):
    """Insert dataframe rows into MySQL using pure mysql.connector."""
    conn   = get_connection()
    cursor = conn.cursor()

    # Build INSERT statement from dataframe columns
    cols        = ", ".join(df.columns)
    placeholders= ", ".join(["%s"] * len(df.columns))
    sql         = f"INSERT IGNORE INTO {table_name} ({cols}) VALUES ({placeholders})"

    # Convert dataframe rows to list of tuples
    # Convert any numpy/pandas types to native Python types MySQL understands
    rows = []
    for row in df.itertuples(index=False):
        clean_row = []
        for val in row:
            if pd.isna(val) if not isinstance(val, (str, date, datetime)) else False:
                clean_row.append(None)
            elif hasattr(val, 'item'):   # numpy scalar → python scalar
                clean_row.append(val.item())
            elif isinstance(val, (date, datetime)):
                clean_row.append(str(val))
            else:
                clean_row.append(val)
        rows.append(tuple(clean_row))

    # Insert in chunks of 1000
    chunk_size = 1000
    for i in range(0, len(rows), chunk_size):
        cursor.executemany(sql, rows[i:i+chunk_size])
        conn.commit()

    cursor.close()
    conn.close()
    print(f"  ✅ Loaded {len(df):,} rows into {table_name}")



def build_dim_date(start="2022-01-01", end="2024-12-31"):
    dates = pd.date_range(start, end, freq='D')

    def get_season(date):
        month = date.month
        if month in [5, 6]:      return "pre_monsoon_cyclone"
        elif month in [7, 8, 9]: return "monsoon"
        elif month in [10, 11]:  return "post_monsoon_cyclone"
        else:                    return "normal"

    df = pd.DataFrame({
        "date_id":      [str(d.date()) for d in dates],
        "year":         dates.year.tolist(),
        "month":        dates.month.tolist(),
        "quarter":      dates.quarter.tolist(),
        "week_of_year": dates.isocalendar().week.values.tolist(),
        "day_of_week":  dates.dayofweek.tolist(),
        "is_weekend":   (dates.dayofweek >= 5).astype(int).tolist(),
        "is_q4":        (dates.month >= 10).astype(int).tolist(),
        "season":       [get_season(d) for d in dates],
    })
    print(f"  Built dim_date: {len(df):,} rows")
    return df



def prepare_ports(df):
    return df.rename(columns={"country": "country_name", "region": "region_name"})

def prepare_routes(df):
    return df.rename(columns={
        "origin":      "origin_port_id",
        "destination": "dest_port_id",
        "corridor":    "corridor_name"
    })
def prepare_weather(df):
    df["ts_utc"]  = pd.to_datetime(df["ts_utc"]).dt.strftime('%Y-%m-%d %H:%M:%S')
    df["date_id"] = pd.to_datetime(df["ts_utc"]).dt.strftime('%Y-%m-%d')
    return df

def prepare_port_calls(df):
    for col in ["arrival_ts", "berth_ts", "departure_ts"]:
        df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d %H:%M:%S')
    df["date_id"] = pd.to_datetime(df["arrival_ts"]).dt.strftime('%Y-%m-%d')
    return df

def prepare_freight_rates(df):
    df["week_start"] = pd.to_datetime(df["week_start"]).dt.strftime('%Y-%m-%d')
    df["date_id"]    = df["week_start"]
    return df

def prepare_trade_news(df):
    df["publish_ts"] = pd.to_datetime(df["publish_ts"]).dt.strftime('%Y-%m-%d %H:%M:%S')
    df["date_id"]    = pd.to_datetime(df["publish_ts"]).dt.strftime('%Y-%m-%d')
    return df



def main():
    print("\n🔌 Connecting to MySQL...")
    conn = get_connection()
    print(f"  Connected: {conn.is_connected()}")
    conn.close()

    
    print("\n── Loading dimension tables ──")

    print("\n[1/4] dim_date")
    push_to_mysql(build_dim_date(), "dim_date")

    print("\n[2/4] dim_port")
    push_to_mysql(prepare_ports(load_csv("ports.csv")), "dim_port")

    print("\n[3/4] dim_vessel")
    push_to_mysql(load_csv("vessels.csv"), "dim_vessel")

    print("\n[4/4] dim_route")
    push_to_mysql(prepare_routes(load_csv("routes.csv")), "dim_route")

    
    print("\n── Loading fact tables ──")

    print("\n[5/8] fact_weather_marine")
    push_to_mysql(prepare_weather(load_csv("weather_marine.csv")), "fact_weather_marine")

    print("\n[6/8] fact_port_calls")
    push_to_mysql(prepare_port_calls(load_csv("port_calls.csv")), "fact_port_calls")

    print("\n[7/8] fact_freight_rates")
    push_to_mysql(prepare_freight_rates(load_csv("freight_rates.csv")), "fact_freight_rates")

    print("\n[8/8] fact_trade_news")
    push_to_mysql(prepare_trade_news(load_csv("trade_news.csv")), "fact_trade_news")

    print("\n✅ All data loaded into MySQL successfully.")
    print("   Open MySQL Workbench and run:")
    print("   SELECT COUNT(*) FROM fact_port_calls;")



if __name__ == "__main__":
    print("\n[4/4] dim_route")
    r = load_csv("routes.csv")
    print("Columns:", r.columns.tolist())  # ← add this
    push_to_mysql(prepare_routes(r), "dim_route")
    main()