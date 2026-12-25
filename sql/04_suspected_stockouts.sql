-- The source has no stock levels, so an empty shelf looks like zero demand.
-- This flags runs of zero-sales days that are very unlikely for the product's own recent pattern.
-- Rule: in the last 104 complete weeks, a run of at least 3 zero days, ended by a sale,
-- whose probability is below 1 in 10,000 given the share of zero days in the 56 days before the run.
CREATE OR REPLACE TABLE zero_runs AS
WITH on_sale AS (
    SELECT d.item_id, d.store_id, d.dept_id, d.day_no, d.units, p.price
    FROM daily d JOIN prices p USING (store_id, item_id, week_id)
    WHERE NOT (month(d.date) = 12 AND day(d.date) = 25)      -- stores are closed on Christmas Day
      AND d.day_no > (277 - 104 - 9) * 7 AND d.day_no <= 277 * 7
), marked AS (
    SELECT *,
           sum((units > 0)::INT) OVER w AS island,           -- changes only when something is sold
           avg((units = 0)::INT) OVER before AS zero_share,
           avg(units) OVER before AS daily_rate,
           count(*) OVER before AS history
    FROM on_sale
    WINDOW w AS (PARTITION BY item_id, store_id ORDER BY day_no),
           before AS (PARTITION BY item_id, store_id ORDER BY day_no ROWS BETWEEN 56 PRECEDING AND 1 PRECEDING)
)
SELECT item_id, store_id, dept_id, island, min(day_no) AS first_day, max(day_no) AS last_day, count(*) AS days,
       arg_min(zero_share, day_no) AS zero_share, arg_min(daily_rate, day_no) AS daily_rate,
       arg_min(history, day_no) AS history, avg(price) AS price,
       max(day_no) < 277 * 7 AS ended_by_sale
FROM marked WHERE units = 0 GROUP BY item_id, store_id, dept_id, island;

CREATE OR REPLACE TABLE suspected_stockouts AS
SELECT *, days * daily_rate AS missed_units, days * daily_rate * price AS missed_revenue
FROM zero_runs
WHERE days >= 3 AND history = 56 AND ended_by_sale AND first_day > (277 - 104) * 7
  -- one zero is added to the count so that a product with no zero days does not get probability 0
  AND pow((zero_share * 56 + 1) / 58, days) < 0.0001;

COPY (
    WITH base AS (
        SELECT d.dept_id, count(*) AS days_on_sale, sum(d.units * p.price) AS revenue
        FROM daily d JOIN prices p USING (store_id, item_id, week_id)
        WHERE d.day_no > (277 - 104) * 7 AND d.day_no <= 277 * 7 GROUP BY 1
    ), flagged AS (
        SELECT dept_id, count(*) AS runs, sum(days) AS days, sum(days) FILTER (days <= 14) AS short_days,
               sum(missed_revenue) AS missed_revenue, median(days) AS median_days
        FROM suspected_stockouts GROUP BY 1
    )
    SELECT dept_id, runs, median_days, round(days / days_on_sale, 4) AS share_of_days,
           round(short_days / days_on_sale, 4) AS share_of_days_in_runs_up_to_14_days,
           round(missed_revenue) AS missed_revenue_two_years, round(missed_revenue / revenue, 4) AS share_of_revenue
    FROM base JOIN flagged USING (dept_id)
    UNION ALL
    SELECT 'ALL', sum(runs), (SELECT median(days) FROM suspected_stockouts), round(sum(days) / sum(days_on_sale), 4),
           round(sum(short_days) / sum(days_on_sale), 4), round(sum(missed_revenue)),
           round(sum(missed_revenue) / sum(revenue), 4)
    FROM base JOIN flagged USING (dept_id)
    ORDER BY 1
) TO 'results/suspected_stockouts.csv' (HEADER);

-- Estimated missed units per week, used only in a robustness check. Rounded so that every run gives the same file.
COPY (
    SELECT item_id, store_id, CAST(ceil(day / 7.0) AS INT) AS week_no, round(sum(daily_rate), 6) AS missed_units
    FROM (SELECT item_id, store_id, daily_rate, unnest(range(first_day, last_day + 1)) AS day FROM suspected_stockouts)
    GROUP BY ALL
) TO 'data/build/missed_units.parquet';
