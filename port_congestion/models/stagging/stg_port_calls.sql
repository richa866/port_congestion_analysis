

SELECT
    call_id,
    vessel_id,
    port_id,
    DATE(arrival_ts)            AS date_id,
    arrival_ts,
    berth_ts,
    departure_ts,
    wait_hrs,
    turnaround_hours,
    storm_flag,
    wave_height_m
FROM port_congestion.fact_port_calls
WHERE arrival_ts IS NOT NULL


-- This is just selecting from fact_port_calls and doing two things:

-- DATE(arrival_ts) — converts the full timestamp 2022-01-01 08:32:00 to just 2022-01-01 so we can group by day later
-- WHERE arrival_ts IS NOT NULL — removes any rows where arrival time is missing

-- That's it. No aggregation. No JOIN. Just clean the data and pass it forward.
