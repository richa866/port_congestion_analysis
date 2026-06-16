-- mart_corridor_weekly.sql
-- One row per corridor per week.
-- Aggregates freight rates, port calls, and news disruption scores.

WITH freight_weekly AS (

    -- Step 1: Weekly freight rate per corridor
    SELECT
        corridor_name,
        week_start,
        ROUND(AVG(spot_rate_usd), 2)            AS avg_spot_rate_usd,
        ROUND(AVG(bunker_surcharge_usd), 2)      AS avg_bunker_usd,
        ROUND(AVG(congestion_surcharge_usd), 2)  AS avg_congestion_surcharge_usd
    FROM port_congestion.fact_freight_rates
    GROUP BY corridor_name, week_start

),

freight_with_lag AS (

    -- Step 2: Add previous week's rate using LAG window function
    -- This lets us calculate week-over-week % change
    SELECT
        corridor_name,
        week_start,
        avg_spot_rate_usd,
        LAG(avg_spot_rate_usd, 1)
            OVER (
                PARTITION BY corridor_name
                ORDER BY week_start
            )                                    AS prev_week_rate
    FROM freight_weekly

),

news_weekly AS (

    -- Step 3: Average disruption score from trade news per week
    SELECT
        region_name,
        DATE(DATE_SUB(publish_ts,
            INTERVAL WEEKDAY(publish_ts) DAY))   AS week_start,
        ROUND(AVG(disruption_score), 3)          AS avg_disruption_score,
        ROUND(AVG(sentiment_score), 3)           AS avg_sentiment_score
    FROM port_congestion.fact_trade_news
    GROUP BY region_name, week_start

)

-- Step 4: Final JOIN and rate change calculation
SELECT
    f.corridor_name,
    f.week_start,
    f.avg_spot_rate_usd,

    -- Week over week % change in freight rate
    CASE
        WHEN f.prev_week_rate IS NULL OR f.prev_week_rate = 0 THEN 0
        ELSE ROUND(
            (f.avg_spot_rate_usd - f.prev_week_rate) / f.prev_week_rate * 100
        , 3)
    END                                          AS rate_change_pct_wow,

    COALESCE(n.avg_disruption_score, 0)          AS avg_disruption_score,
    COALESCE(n.avg_sentiment_score, 0)           AS avg_sentiment_score

FROM freight_with_lag f
LEFT JOIN news_weekly n
    ON n.week_start = f.week_start