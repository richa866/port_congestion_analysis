-- stg_weather.sql
-- Cleans fact_weather_marine for use in mart models.

SELECT
    obs_id,
    port_id,
    DATE(ts_utc)                AS date_id,
    wave_height_m,
    wind_speed_knots,
    storm_flag
FROM port_congestion.fact_weather_marine
WHERE ts_utc IS NOT NULL