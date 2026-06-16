

-- ── Drop existing tables (safe rebuild) 
DROP TABLE IF EXISTS mart_port_daily     CASCADE;
DROP TABLE IF EXISTS mart_corridor_weekly CASCADE;
DROP TABLE IF EXISTS fact_trade_news     CASCADE;
DROP TABLE IF EXISTS fact_freight_rates  CASCADE;
DROP TABLE IF EXISTS fact_weather_marine CASCADE;
DROP TABLE IF EXISTS fact_port_calls     CASCADE;
DROP TABLE IF EXISTS fact_vessel_positions CASCADE;
DROP TABLE IF EXISTS dim_route           CASCADE;
DROP TABLE IF EXISTS dim_vessel          CASCADE;
DROP TABLE IF EXISTS dim_port            CASCADE;
DROP TABLE IF EXISTS dim_date            CASCADE;


-- DIMENSION TABLES


CREATE TABLE dim_date (
    date_id       DATE         PRIMARY KEY,
    year          SMALLINT     NOT NULL,
    month         SMALLINT     NOT NULL,
    quarter       SMALLINT     NOT NULL,
    week_of_year  SMALLINT     NOT NULL,
    day_of_week   SMALLINT     NOT NULL,
    is_weekend    BOOLEAN      NOT NULL,
    is_q4         BOOLEAN      NOT NULL,   -- Oct-Dec surge flag
    season        VARCHAR(20)  NOT NULL    -- cyclone_season, monsoon, normal
);

CREATE TABLE dim_port (
    port_id         VARCHAR(10)   PRIMARY KEY,
    port_name       VARCHAR(100)  NOT NULL,
    country_name    VARCHAR(100)  NOT NULL,
    region_name     VARCHAR(50)   NOT NULL,
    lat             NUMERIC(8,5)  NOT NULL,
    lon             NUMERIC(8,5)  NOT NULL,
    port_type       VARCHAR(50)   NOT NULL,  -- Container, Bulk, Tanker
    base_congestion NUMERIC(4,2)             -- 0.0 to 1.0
);

CREATE TABLE dim_vessel (
    vessel_id       VARCHAR(10)   PRIMARY KEY,
    imo_number      VARCHAR(20)   UNIQUE NOT NULL,
    vessel_type     VARCHAR(50)   NOT NULL,
    capacity_teu    INTEGER       NOT NULL,
    operator_name   VARCHAR(100),
    flag_country    VARCHAR(100),
    avg_speed_knots NUMERIC(5,1)
);

CREATE TABLE dim_route (
    route_id        VARCHAR(10)   PRIMARY KEY,
    origin_port_id  VARCHAR(10),             -- can be non-Indian port
    dest_port_id    VARCHAR(10),
    corridor_name   VARCHAR(100)  NOT NULL,
    distance_nm     INTEGER
);


-- FACT TABLES


CREATE TABLE fact_port_calls (
    call_id           VARCHAR(20)   PRIMARY KEY,
    vessel_id         VARCHAR(10)   REFERENCES dim_vessel(vessel_id),
    port_id           VARCHAR(10)   REFERENCES dim_port(port_id),
    date_id           DATE          REFERENCES dim_date(date_id),
    arrival_ts        TIMESTAMP     NOT NULL,
    berth_ts          TIMESTAMP,
    departure_ts      TIMESTAMP,
    wait_hrs          NUMERIC(8,2),
    turnaround_hours  NUMERIC(8,2),
    storm_flag        SMALLINT      DEFAULT 0,
    wave_height_m     NUMERIC(5,2)
);

CREATE TABLE fact_weather_marine (
    obs_id            VARCHAR(30)   PRIMARY KEY,
    port_id           VARCHAR(10)   REFERENCES dim_port(port_id),
    date_id           DATE          REFERENCES dim_date(date_id),
    ts_utc            TIMESTAMP     NOT NULL,
    wave_height_m     NUMERIC(5,2),
    wind_speed_knots  NUMERIC(6,2),
    storm_flag        SMALLINT      DEFAULT 0
);

CREATE TABLE fact_freight_rates (
    rate_id                   VARCHAR(20)   PRIMARY KEY,
    corridor_name             VARCHAR(100),
    date_id                   DATE          REFERENCES dim_date(date_id),
    week_start                DATE,
    spot_rate_usd             NUMERIC(10,2),
    bunker_surcharge_usd      NUMERIC(10,2),
    congestion_surcharge_usd  NUMERIC(10,2)
);

CREATE TABLE fact_trade_news (
    news_id           VARCHAR(20)   PRIMARY KEY,
    region_name       VARCHAR(100),
    date_id           DATE          REFERENCES dim_date(date_id),
    publish_ts        TIMESTAMP,
    event_type        VARCHAR(50),
    headline          TEXT,
    sentiment_score   NUMERIC(5,3),
    disruption_score  NUMERIC(5,3)
);

-- MART TABLES


CREATE TABLE mart_port_daily (
    port_id               VARCHAR(10),
    date_id               DATE,
    queue_len             INTEGER,
    avg_wait_hrs          NUMERIC(8,2),
    avg_turnaround_hrs    NUMERIC(8,2),
    total_vessel_calls    INTEGER,
    storm_flag            SMALLINT,
    avg_wave_height_m     NUMERIC(5,2),
    congestion_index      NUMERIC(5,3),   -- 0.0 to 1.0, engineered score
    -- ML target variables (filled by dbt)
    target_avg_wait_hrs_next_3d   NUMERIC(8,2),
    target_congestion_alert_flag  SMALLINT,
    PRIMARY KEY (port_id, date_id)
);

CREATE TABLE mart_corridor_weekly (
    corridor_name             VARCHAR(100),
    week_start                DATE,
    avg_spot_rate_usd         NUMERIC(10,2),
    rate_change_pct_wow       NUMERIC(8,3),  -- week over week % change
    avg_disruption_score      NUMERIC(5,3),
    total_vessel_calls        INTEGER,
    avg_wait_hrs              NUMERIC(8,2),
    target_rate_spike_pct_next_7d  NUMERIC(8,3),
    PRIMARY KEY (corridor_name, week_start)
);



CREATE INDEX idx_port_calls_port_date  ON fact_port_calls(port_id, date_id);
CREATE INDEX idx_port_calls_vessel     ON fact_port_calls(vessel_id);
CREATE INDEX idx_weather_port_date     ON fact_weather_marine(port_id, date_id);
CREATE INDEX idx_freight_corridor      ON fact_freight_rates(corridor_name, week_start);
CREATE INDEX idx_news_region_date      ON fact_trade_news(region_name, date_id);
CREATE INDEX idx_mart_port_date        ON mart_port_daily(port_id, date_id);