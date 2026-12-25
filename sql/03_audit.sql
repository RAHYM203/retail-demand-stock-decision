-- Facts for docs/data_quality.md. Each query writes one small file.
COPY (
    SELECT 'daily rows' AS fact, count(*)::DOUBLE AS value FROM daily
    UNION ALL SELECT 'product-store series', count(DISTINCT item_id || store_id) FROM daily
    UNION ALL SELECT 'duplicate product-store-days', count(*) - count(DISTINCT (item_id, store_id, day_no)) FROM daily
    UNION ALL SELECT 'units sold, all days', sum(units) FROM daily
    UNION ALL SELECT 'share of product-store-days with zero sales', avg((units = 0)::INT) FROM daily
    UNION ALL SELECT 'daily rows before the product had a price', (SELECT count(*) FROM daily d ANTI JOIN prices p USING (store_id, item_id, week_id))
    UNION ALL SELECT 'units sold in weeks without a price', (SELECT coalesce(sum(units), 0) FROM daily d ANTI JOIN prices p USING (store_id, item_id, week_id))
    UNION ALL SELECT 'share of zero days once on sale', (SELECT avg((units = 0)::INT) FROM daily d SEMI JOIN prices p USING (store_id, item_id, week_id))
    UNION ALL SELECT 'units on Christmas Day', (SELECT sum(units) FROM daily WHERE month(date) = 12 AND day(date) = 25)
    UNION ALL SELECT 'weekly rows', (SELECT count(*) FROM weekly)
    UNION ALL SELECT 'weekly rows with price under 0.10', (SELECT count(*) FROM weekly WHERE price < 0.10)
    UNION ALL SELECT 'units in the dropped two-day week', (SELECT sum(units) FROM daily WHERE week_id = 11617)
    UNION ALL SELECT 'gaps in price history', (SELECT sum(span - n) FROM (SELECT max(week_no) - min(week_no) + 1 AS span, count(*) AS n FROM weekly GROUP BY item_id, store_id))
) TO 'results/data_audit.csv' (HEADER);

COPY (
    SELECT dept_id, count(DISTINCT item_id) AS products, sum(units) AS units, round(sum(revenue)) AS revenue,
           round(sum(revenue) / sum(units), 2) AS average_price,
           round(sum(units) / count(*), 2) AS units_per_store_week, round(avg((units = 0)::INT), 3) AS zero_week_share
    FROM weekly WHERE week_no > 277 - 52 GROUP BY 1 ORDER BY 1
) TO 'results/department_profile.csv' (HEADER);
