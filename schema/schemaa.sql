USE port_congestion;

-- Drop existing tables (safe rebuild)
DROP TABLE IF EXISTS mart_corridor_weekly;
DROP TABLE IF EXISTS mart_port_daily;
DROP TABLE IF EXISTS fact_trade_news;
DROP TABLE IF EXISTS fact_freight_rates;
DROP TABLE IF EXISTS fact_weather_marine;
DROP TABLE IF EXISTS fact_port_calls;
DROP TABLE IF EXISTS dim_route;
DROP TABLE IF EXISTS dim_vessel;
DROP TABLE IF EXISTS dim_port;
DROP TABLE IF EXISTS dim_date;

-- DIMENSION TABLES

CREATE TABLE dim_date (
    date_id      DATE        PRIMARY KEY,
    year         INT         NOT NULL,
    month        INT         NOT NULL,
    quarter      INT         NOT NULL,
    week_of_year INT         NOT NULL,
    day_of_week  INT         NOT NULL,
    is_weekend   TINYINT     NOT NULL,
    is_q4        TINYINT     NOT NULL,
    season       VARCHAR(20) NOT NULL
);

CREATE TABLE dim_port (
    port_id         VARCHAR(10)  PRIMARY KEY,
    port_name       VARCHAR(100) NOT NULL,
    country_name    VARCHAR(100) NOT NULL,
    region_name     VARCHAR(50)  NOT NULL,
    lat             DECIMAL(8,5) NOT NULL,
    lon             DECIMAL(8,5) NOT NULL,
    port_type       VARCHAR(50)  NOT NULL,
    base_congestion DECIMAL(4,2)
);

CREATE TABLE dim_vessel (
    vessel_id       VARCHAR(10)  PRIMARY KEY,
    imo_number      VARCHAR(20)  NOT NULL UNIQUE,
    vessel_type     VARCHAR(50)  NOT NULL,
    capacity_teu    INT          NOT NULL,
    operator_name   VARCHAR(100),
    flag_country    VARCHAR(100),
    avg_speed_knots DECIMAL(5,1)
);

CREATE TABLE dim_route (
    route_id       VARCHAR(10)  PRIMARY KEY,
    origin_port_id VARCHAR(10),
    dest_port_id   VARCHAR(10),
    corridor_name  VARCHAR(100) NOT NULL,
    distance_nm    INT
);

-- FACT TABLES

CREATE TABLE fact_port_calls (
    call_id          VARCHAR(20)  PRIMARY KEY,
    vessel_id        VARCHAR(10),
    port_id          VARCHAR(10),
    date_id          DATE,
    arrival_ts       DATETIME     NOT NULL,
    berth_ts         DATETIME,
    departure_ts     DATETIME,
    wait_hrs         DECIMAL(8,2),
    turnaround_hours DECIMAL(8,2),
    storm_flag       TINYINT      DEFAULT 0,
    wave_height_m    DECIMAL(5,2),
    FOREIGN KEY (vessel_id) REFERENCES dim_vessel(vessel_id),
    FOREIGN KEY (port_id)   REFERENCES dim_port(port_id),
    FOREIGN KEY (date_id)   REFERENCES dim_date(date_id)
);

CREATE TABLE fact_weather_marine (
    obs_id           VARCHAR(30)  PRIMARY KEY,
    port_id          VARCHAR(10),
    date_id          DATE,
    ts_utc           DATETIME     NOT NULL,
    wave_height_m    DECIMAL(5,2),
    wind_speed_knots DECIMAL(6,2),
    storm_flag       TINYINT      DEFAULT 0,
    FOREIGN KEY (port_id)  REFERENCES dim_port(port_id),
    FOREIGN KEY (date_id)  REFERENCES dim_date(date_id)
);

CREATE TABLE fact_freight_rates (
    rate_id                  VARCHAR(20)  PRIMARY KEY,
    corridor_name            VARCHAR(100),
    date_id                  DATE,
    week_start               DATE,
    spot_rate_usd            DECIMAL(10,2),
    bunker_surcharge_usd     DECIMAL(10,2),
    congestion_surcharge_usd DECIMAL(10,2),
    FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
);

CREATE TABLE fact_trade_news (
    news_id          VARCHAR(20)  PRIMARY KEY,
    region_name      VARCHAR(100),
    date_id          DATE,
    publish_ts       DATETIME,
    event_type       VARCHAR(50),
    headline         TEXT,
    sentiment_score  DECIMAL(5,3),
    disruption_score DECIMAL(5,3),
    FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
);

-- MART TABLES (empty shells — dbt fills  later)

CREATE TABLE mart_port_daily (
    port_id                      VARCHAR(10),
    date_id                      DATE,
    queue_len                    INT,
    avg_wait_hrs                 DECIMAL(8,2),
    avg_turnaround_hrs           DECIMAL(8,2),
    total_vessel_calls           INT,
    storm_flag                   TINYINT,
    avg_wave_height_m            DECIMAL(5,2),
    congestion_index             DECIMAL(5,3),
    target_avg_wait_hrs_next_3d  DECIMAL(8,2),
    target_congestion_alert_flag TINYINT,
    PRIMARY KEY (port_id, date_id)
);

CREATE TABLE mart_corridor_weekly (
    corridor_name                VARCHAR(100),
    week_start                   DATE,
    avg_spot_rate_usd            DECIMAL(10,2),
    rate_change_pct_wow          DECIMAL(8,3),
    avg_disruption_score         DECIMAL(5,3),
    total_vessel_calls           INT,
    avg_wait_hrs                 DECIMAL(8,2),
    target_rate_spike_pct_next_7d DECIMAL(8,3),
    PRIMARY KEY (corridor_name, week_start)
);

-- INDEXES

CREATE INDEX idx_port_calls_port_date ON fact_port_calls(port_id, date_id);
CREATE INDEX idx_port_calls_vessel    ON fact_port_calls(vessel_id);
CREATE INDEX idx_weather_port_date    ON fact_weather_marine(port_id, date_id);
CREATE INDEX idx_freight_corridor     ON fact_freight_rates(corridor_name, week_start);
CREATE INDEX idx_news_region_date     ON fact_trade_news(region_name, date_id);
CREATE INDEX idx_mart_port_date       ON mart_port_daily(port_id, date_id);




SELECT 
    p.port_name,
    COUNT(*) as total_calls,
    ROUND(AVG(f.wait_hrs), 2) as avg_wait_hrs
FROM fact_port_calls f
JOIN dim_port p ON f.port_id = p.port_id
GROUP BY p.port_name
ORDER BY avg_wait_hrs DESC;



