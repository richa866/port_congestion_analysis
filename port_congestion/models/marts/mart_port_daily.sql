-- mart_port_daily.sql
-- One row per port per day.
-- Aggregates port calls and weather into a daily congestion summary.
-- This is what the ML model and Tableau dashboard read from.

WITH port_calls_daily AS (

    -- Step 1: Aggregate port calls by port and day
    SELECT
        port_id,
        date_id,
        COUNT(call_id)              AS total_vessel_calls,
        ROUND(AVG(wait_hrs), 2)     AS avg_wait_hrs,
        ROUND(AVG(turnaround_hours), 2) AS avg_turnaround_hrs,
        COUNT(call_id)              AS queue_len
    FROM {{ ref('stg_port_calls') }}
    GROUP BY port_id, date_id

),

weather_daily AS (

    -- Step 2: Get daily weather per port
    SELECT
        port_id,
        date_id,
        ROUND(AVG(wave_height_m), 2)    AS avg_wave_height_m,
        MAX(storm_flag)                  AS storm_flag
    FROM {{ ref('stg_weather') }}
    GROUP BY port_id, date_id

)

-- Step 3: JOIN both together and calculate congestion index
SELECT
    p.port_id,
    p.date_id,
    p.total_vessel_calls,
    p.avg_wait_hrs,
    p.avg_turnaround_hrs,
    p.queue_len,
    COALESCE(w.avg_wave_height_m, 0)    AS avg_wave_height_m,
    COALESCE(w.storm_flag, 0)           AS storm_flag,

    -- Congestion index: normalized score between 0 and 1
    -- Formula: weighted average of wait time and queue length signals
    ROUND(
        LEAST(1.0,
            (p.avg_wait_hrs / 50.0) * 0.6 +
            (p.queue_len / 15.0) * 0.4
        ), 3
    )                                   AS congestion_index

FROM port_calls_daily p
LEFT JOIN weather_daily w
    ON p.port_id = w.port_id
    AND p.date_id = w.date_id