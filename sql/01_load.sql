-- Raw files to typed tables. One sales row per product, store and day.
CREATE OR REPLACE TABLE calendar AS
SELECT date, wm_yr_wk AS week_id, d AS day_id, CAST(substr(d, 3) AS INT) AS day_no,
       event_name_1, event_type_1, event_name_2, event_type_2, snap_CA, snap_TX, snap_WI
FROM read_csv('data/raw/calendar.csv');

CREATE OR REPLACE TABLE prices AS
SELECT store_id, item_id, wm_yr_wk AS week_id, sell_price AS price
FROM read_csv('data/raw/sell_prices.csv');

CREATE OR REPLACE TABLE daily AS
WITH long AS (
    UNPIVOT (SELECT * EXCLUDE (id) FROM read_csv('data/raw/sales_train_evaluation.csv'))
    ON COLUMNS('^d_[0-9]+$') INTO NAME day_id VALUE units
)
SELECT l.item_id, l.dept_id, l.cat_id, l.store_id, l.state_id,
       c.day_no, c.date, c.week_id, CAST(l.units AS INT) AS units
FROM long l JOIN calendar c USING (day_id);
