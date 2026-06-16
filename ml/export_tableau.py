

import pandas as pd
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

HOST     = os.environ.get("MYSQL_HOST", "127.0.0.1")
PORT     = int(os.environ.get("MYSQL_PORT", 3306))
USER     = os.environ.get("MYSQL_USER", "root")
PASSWORD = os.environ.get("SQLPASSWORD")
DATABASE = os.environ.get("MYSQL_DATABASE", "port_congestion")

def get_conn():
    return mysql.connector.connect(
        host=HOST, port=PORT, user=USER,
        password=PASSWORD, database=DATABASE
    )

OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
os.makedirs(OUT, exist_ok=True)


print("Exporting ports_daily...")
conn = get_conn()
df = pd.read_sql("""
    SELECT
        p.port_name,
        p.region_name,
        p.port_type,
        p.lat,
        p.lon,
        m.date_id,
        m.avg_wait_hrs,
        m.avg_turnaround_hrs,
        m.total_vessel_calls,
        m.queue_len,
        m.storm_flag,
        m.avg_wave_height_m,
        m.congestion_index,
        m.target_avg_wait_hrs_next_3d,
        m.target_congestion_alert_flag,
        m.anomaly_flag
    FROM mart_port_daily m
    JOIN dim_port p ON m.port_id = p.port_id
    ORDER BY p.port_name, m.date_id
""", conn)
conn.close()
df.to_csv(f"{OUT}/ports_daily_full.csv", index=False)
print(f"  Saved {len(df):,} rows → ports_daily_full.csv")


print("Exporting corridor_weekly...")
conn = get_conn()
df2 = pd.read_sql("SELECT * FROM mart_corridor_weekly ORDER BY corridor_name, week_start", conn)
conn.close()
df2.to_csv(f"{OUT}/corridor_weekly_full.csv", index=False)
print(f"  Saved {len(df2):,} rows → corridor_weekly_full.csv")

print("\n✅ Done. Load these CSVs into Tableau.")