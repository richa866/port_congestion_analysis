
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import random


np.random.seed(42)
random.seed(42)
#Without seeds, every run gives different numbers, which breaks your ML model training consistency.


OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'synthetic')
os.makedirs(OUT, exist_ok=True)



PORTS = [
    {"port_id": "P01", "port_name": "JNPT",          "country": "India", "region": "West",  "lat": 18.93, "lon": 72.94, "port_type": "Container", "base_congestion": 0.75},
    {"port_id": "P02", "port_name": "Mundra",         "country": "India", "region": "West",  "lat": 22.73, "lon": 69.71, "port_type": "Container", "base_congestion": 0.65},
    {"port_id": "P03", "port_name": "Deendayal",      "country": "India", "region": "West",  "lat": 23.02, "lon": 70.22, "port_type": "Bulk",      "base_congestion": 0.55},
    {"port_id": "P04", "port_name": "Chennai",        "country": "India", "region": "East",  "lat": 13.08, "lon": 80.29, "port_type": "Container", "base_congestion": 0.60},
    {"port_id": "P05", "port_name": "Paradip",        "country": "India", "region": "East",  "lat": 20.26, "lon": 86.67, "port_type": "Bulk",      "base_congestion": 0.50},
    {"port_id": "P06", "port_name": "Vizag",          "country": "India", "region": "East",  "lat": 17.68, "lon": 83.28, "port_type": "Bulk",      "base_congestion": 0.55},
    {"port_id": "P07", "port_name": "Cochin",         "country": "India", "region": "South", "lat":  9.96, "lon": 76.24, "port_type": "Container", "base_congestion": 0.50},
    {"port_id": "P08", "port_name": "New Mangalore",  "country": "India", "region": "West",  "lat": 12.92, "lon": 74.81, "port_type": "Tanker",    "base_congestion": 0.45},
    {"port_id": "P09", "port_name": "Mormugao",       "country": "India", "region": "West",  "lat": 15.41, "lon": 73.80, "port_type": "Bulk",      "base_congestion": 0.40},
    {"port_id": "P10", "port_name": "Tuticorin",      "country": "India", "region": "South", "lat":  8.76, "lon": 78.13, "port_type": "Container", "base_congestion": 0.45},
    {"port_id": "P11", "port_name": "Kolkata",        "country": "India", "region": "East",  "lat": 22.55, "lon": 88.33, "port_type": "Container", "base_congestion": 0.50},
    {"port_id": "P12", "port_name": "Haldia",         "country": "India", "region": "East",  "lat": 21.96, "lon": 88.07, "port_type": "Bulk",      "base_congestion": 0.48},
]



VESSEL_TYPES = {
    "Container": {"count": 80,  "capacity_range": (1000, 20000), "speed_range": (14, 22)},
    "Bulk":      {"count": 80,  "capacity_range": (30000, 200000), "speed_range": (10, 15)},
    "Tanker":    {"count": 40,  "capacity_range": (50000, 300000), "speed_range": (12, 16)},
}

OPERATORS = [
    "Maersk", "MSC", "COSCO", "Evergreen", "Hapag-Lloyd",
    "SCI", "Great Eastern", "Shipping Corp India", "Anglo-Eastern", "Synergy Marine"
]

FLAGS = ["India", "Panama", "Liberia", "Marshall Islands", "Singapore", "Hong Kong"]

def generate_vessels():
    vessels = []
    vid = 1
    for vtype, cfg in VESSEL_TYPES.items():
        for _ in range(cfg["count"]):
            vessels.append({
                "vessel_id":    f"V{vid:03d}",
                "imo_number":   f"IMO{9000000 + vid}",
                "vessel_type":  vtype,
                "capacity_teu": random.randint(*cfg["capacity_range"]),
                "operator_name":random.choice(OPERATORS),
                "flag_country": random.choice(FLAGS),
                "avg_speed_knots": round(random.uniform(*cfg["speed_range"]), 1),
            })
            vid += 1
    return pd.DataFrame(vessels)



ROUTES = [
    # Domestic corridors
    {"route_id": "R01", "origin": "P01", "destination": "P04", "corridor": "JNPT–Chennai",       "distance_nm": 840},
    {"route_id": "R02", "origin": "P01", "destination": "P07", "corridor": "JNPT–Cochin",         "distance_nm": 900},
    {"route_id": "R03", "origin": "P04", "destination": "P06", "corridor": "Chennai–Vizag",        "distance_nm": 620},
    {"route_id": "R04", "origin": "P02", "destination": "P01", "corridor": "Mundra–JNPT",          "distance_nm": 310},
    # International corridors (India leg)
    {"route_id": "R05", "origin": "SGSIN", "destination": "P01", "corridor": "Singapore–JNPT",    "distance_nm": 2650},
    {"route_id": "R06", "origin": "CNSHA", "destination": "P01", "corridor": "Shanghai–JNPT",     "distance_nm": 4800},
    {"route_id": "R07", "origin": "AEDXB", "destination": "P01", "corridor": "Dubai–JNPT",        "distance_nm": 1200},
    {"route_id": "R08", "origin": "NLRTM", "destination": "P01", "corridor": "Rotterdam–JNPT",    "distance_nm": 7800},
    {"route_id": "R09", "origin": "CNSHA", "destination": "P04", "corridor": "Shanghai–Chennai",  "distance_nm": 5100},
    {"route_id": "R10", "origin": "SGSIN", "destination": "P07", "corridor": "Singapore–Cochin",  "distance_nm": 2200},
]



def seasonal_wave_multiplier(date, region):
    """Returns a multiplier based on cyclone season for each coast."""
    month = date.month
    if region == "West":
        # Arabian Sea cyclone seasons
        if month in [5, 6]:        return 2.5   # pre-monsoon peak
        elif month in [10, 11]:    return 2.0   # post-monsoon
        elif month in [7, 8, 9]:   return 1.5   # monsoon swell
        else:                      return 1.0
    elif region in ["East", "South"]:
        # Bay of Bengal cyclone season
        if month in [10, 11, 12]:  return 2.8
        elif month in [5, 6]:      return 1.8
        else:                      return 1.0
    return 1.0

def generate_weather(ports_df, start_date, end_date):
    records = []
    dates = pd.date_range(start_date, end_date, freq='D')

    for _, port in ports_df.iterrows():
        # Each port gets its own storm event calendar
        # Storms last 3-7 days and happen ~6 times per year
        storm_days = set()
        for _ in range(5):  # ~4 storms/year × 3 years
            storm_start = random.choice(range(len(dates)))
            storm_len   = random.randint(3, 7)
            for d in range(storm_len):
                if storm_start + d < len(dates):
                    storm_days.add(storm_start + d)

        for i, date in enumerate(dates):
            multiplier  = seasonal_wave_multiplier(date, port["region"])
            base_wave   = np.random.lognormal(mean=0.3, sigma=0.4)  # typically 0.5–2.5m
            storm_boost = 2.5 if i in storm_days else 1.0
            wave_height = round(min(base_wave * multiplier * storm_boost, 9.0), 2)

            records.append({
                "obs_id":           f"{port['port_id']}__{date.strftime('%Y%m%d')}",
                "port_id":          port["port_id"],
                "ts_utc":           date,
                "wave_height_m":    wave_height,
                "wind_speed_knots": round(wave_height * random.uniform(4, 7), 1),
                "storm_flag":       1 if wave_height > 3.5 else 0,
            })

    return pd.DataFrame(records)


OPERATOR_DELAY_SCORES = {
    "Maersk": 0.8, "MSC": 0.9, "COSCO": 1.1, "Evergreen": 1.0,
    "Hapag-Lloyd": 0.85, "SCI": 1.3, "Great Eastern": 1.2,
    "Shipping Corp India": 1.4, "Anglo-Eastern": 1.0, "Synergy Marine": 1.1,
}

def generate_port_calls(ports_df, vessels_df, weather_df, start_date, end_date):
    records  = []
    call_id  = 1
    dates    = pd.date_range(start_date, end_date, freq='D')

    # Build a quick weather lookup: (port_id, date) → storm_flag, wave_height
    wx = weather_df.set_index(['port_id', 'ts_utc'])

    for _, port in ports_df.iterrows():
        # Match vessel types to port type
        if port["port_type"] == "Container":
            eligible = vessels_df[vessels_df["vessel_type"] == "Container"]
        elif port["port_type"] == "Bulk":
            eligible = vessels_df[vessels_df["vessel_type"] == "Bulk"]
        else:
            eligible = vessels_df[vessels_df["vessel_type"] == "Tanker"]

        for date in dates:
            # Seasonal call volume: Q4 gets 20% more traffic
            base_calls = random.randint(3, 8) if port["port_name"] in ["JNPT", "Mundra"] else random.randint(1, 4)
            if date.month in [10, 11, 12]:
                base_calls = int(base_calls * 1.2)

            # Check storm
            try:
                wx_row     = wx.loc[(port["port_id"], date)]
                storm_flag = int(wx_row["storm_flag"])
                wave_h     = float(wx_row["wave_height_m"])
            except KeyError:
                storm_flag, wave_h = 0, 1.0

            # Storm reduces calls (vessels anchor offshore)
            if storm_flag:
                base_calls = max(1, int(base_calls * 0.4))

            for _ in range(base_calls):
                vessel      = eligible.sample(1).iloc[0]
                delay_score = OPERATOR_DELAY_SCORES.get(vessel["operator_name"], 1.0)

                # Wait time logic — based on BPS real average of ~23 hrs
                base_wait = np.random.gamma(shape=3.5, scale=10.0)  # mean ~22.5 hrs
                storm_wait = random.uniform(12, 48) if storm_flag else 0
                # Port congestion multiplier: busier ports wait longer
                congestion_mult = port["base_congestion"] * delay_score
                wait_hrs = round((base_wait + storm_wait) * congestion_mult, 2)

                arrival_ts    = date + timedelta(hours=random.uniform(0, 23))
                berth_ts      = arrival_ts + timedelta(hours=wait_hrs)
                turnaround_hrs= round(np.random.gamma(shape=3, scale=18), 2)  # mean ~54 hrs
                departure_ts  = berth_ts + timedelta(hours=turnaround_hrs)

                records.append({
                    "call_id":          f"C{call_id:06d}",
                    "vessel_id":        vessel["vessel_id"],
                    "port_id":          port["port_id"],
                    "arrival_ts":       arrival_ts,
                    "berth_ts":         berth_ts,
                    "departure_ts":     departure_ts,
                    "wait_hrs":         wait_hrs,
                    "turnaround_hours": turnaround_hrs,
                    "storm_flag":       storm_flag,
                    "wave_height_m":    wave_h,
                })
                call_id += 1

    return pd.DataFrame(records)



CORRIDOR_BASE_RATES = {
    "JNPT–Chennai": 400, "JNPT–Cochin": 450, "Chennai–Vizag": 300,
    "Mundra–JNPT": 350,  "Singapore–JNPT": 900, "Shanghai–JNPT": 1400,
    "Dubai–JNPT": 600,   "Rotterdam–JNPT": 1800, "Shanghai–Chennai": 1500,
    "Singapore–Cochin": 800,
}

def generate_freight_rates(start_date, end_date):
    records  = []
    rate_id  = 1
    weeks    = pd.date_range(start_date, end_date, freq='W')
    bunker   = 450.0  # starting bunker price USD/tonne

    for corridor, base_rate in CORRIDOR_BASE_RATES.items():
        rate = float(base_rate)
        for week in weeks:
            # Random walk for bunker price
            bunker = max(300, min(800, bunker + random.gauss(0, 15)))
            # Random walk for spot rate with mean reversion toward base
            rate   = max(base_rate * 0.6,
                         min(base_rate * 2.5,
                             rate + random.gauss(0, base_rate * 0.03) + (base_rate - rate) * 0.05))
            # Q4 premium
            if week.month in [10, 11, 12]:
                rate *= 1.15

            records.append({
                "rate_id":               f"FR{rate_id:05d}",
                "corridor_name":         corridor,
                "week_start":            week,
                "spot_rate_usd":         round(rate, 2),
                "bunker_surcharge_usd":  round(bunker * 0.12, 2),
                "congestion_surcharge_usd": round(random.uniform(0, 200), 2),
            })
            rate_id += 1

    return pd.DataFrame(records)



EVENT_TEMPLATES = [
    ("storm",       -0.8, 0.9, "Cyclone warning issued for {region} coast, ports on alert"),
    ("strike",      -0.7, 0.8, "Dock workers strike at {region} ports causes vessel delays"),
    ("sanction",    -0.6, 0.7, "New trade sanctions impact cargo flows through {region}"),
    ("closure",     -0.9, 1.0, "Port closure announced at {region} due to infrastructure damage"),
    ("congestion",  -0.5, 0.6, "Severe congestion reported at {region} container terminals"),
    ("war_risk",    -0.8, 0.9, "War risk surcharge applied to {region} shipping lanes"),
    ("normal",       0.1, 0.1, "Trade flows operating normally through {region} corridor"),
    ("recovery",     0.5, 0.2, "Port congestion easing at {region} terminals after clearance"),
]

REGIONS = ["West India", "East India", "Arabian Sea", "Bay of Bengal",
           "Red Sea", "Strait of Hormuz", "Malacca Strait"]

def generate_trade_news(start_date, end_date):
    records  = []
    news_id  = 1
    dates    = pd.date_range(start_date, end_date, freq='D')

    # ~3 news events per week on average
    num_events = int(len(dates) / 7 * 3)

    for _ in range(num_events):
        event_type, sentiment, disruption, template = random.choice(EVENT_TEMPLATES)
        region    = random.choice(REGIONS)
        pub_date  = random.choice(dates)

        records.append({
            "news_id":          f"N{news_id:05d}",
            "region_name":      region,
            "publish_ts":       pub_date,
            "event_type":       event_type,
            "headline":         template.format(region=region),
            "sentiment_score":  round(sentiment + random.gauss(0, 0.1), 3),
            "disruption_score": round(min(1.0, max(0.0, disruption + random.gauss(0, 0.05))), 3),
        })
        news_id += 1

    return pd.DataFrame(records).sort_values("publish_ts").reset_index(drop=True)



def main():
    START = "2022-01-01"
    END   = "2024-12-31"

    print("Generating ports...")
    ports_df = pd.DataFrame(PORTS)
    ports_df.to_csv(f"{OUT}/ports.csv", index=False)

    print("Generating vessels...")
    vessels_df = generate_vessels()
    vessels_df.to_csv(f"{OUT}/vessels.csv", index=False)

    print("Generating routes...")
    routes_df = pd.DataFrame(ROUTES)
    routes_df.to_csv(f"{OUT}/routes.csv", index=False)

    print("Generating weather (3 years × 12 ports)...")
    weather_df = generate_weather(ports_df, START, END)
    weather_df.to_csv(f"{OUT}/weather_marine.csv", index=False)

    print("Generating port calls (this takes ~30 seconds)...")
    calls_df = generate_port_calls(ports_df, vessels_df, weather_df, START, END)
    calls_df.to_csv(f"{OUT}/port_calls.csv", index=False)

    print("Generating freight rates...")
    rates_df = generate_freight_rates(START, END)
    rates_df.to_csv(f"{OUT}/freight_rates.csv", index=False)

    print("Generating trade news...")
    news_df = generate_trade_news(START, END)
    news_df.to_csv(f"{OUT}/trade_news.csv", index=False)

    
    print("\n✅ Synthetic data generated successfully:")
    print(f"   ports.csv          → {len(ports_df):>6,} rows")
    print(f"   vessels.csv        → {len(vessels_df):>6,} rows")
    print(f"   routes.csv         → {len(routes_df):>6,} rows")
    print(f"   weather_marine.csv → {len(weather_df):>6,} rows")
    print(f"   port_calls.csv     → {len(calls_df):>6,} rows")
    print(f"   freight_rates.csv  → {len(rates_df):>6,} rows")
    print(f"   trade_news.csv     → {len(news_df):>6,} rows")
    print(f"\n   All files saved to: {os.path.abspath(OUT)}")

if __name__ == "__main__":
    main()