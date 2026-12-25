-- The working table: one row per product, store and complete week on sale.
-- Weeks run Saturday to Friday, as in the source. The last week has two days only and is dropped.
CREATE OR REPLACE TABLE weeks AS
SELECT week_id, row_number() OVER (ORDER BY week_id) AS week_no, min(date) AS week_start,
       sum(snap_CA) AS snap_CA, sum(snap_TX) AS snap_TX, sum(snap_WI) AS snap_WI,
       count(event_name_1) AS events,
       -- Christmas closes the stores; the days before a big holiday lift sales
       max(coalesce(event_name_1, '') = 'Christmas')::INT AS christmas,
       max(coalesce(event_name_1, '') = 'Thanksgiving')::INT AS thanksgiving,
       max('Easter' IN (coalesce(event_name_1, ''), coalesce(event_name_2, '')))::INT AS easter,
       max(coalesce(event_name_1, '') = 'SuperBowl')::INT AS superbowl,
       max(coalesce(event_name_1, '') IN ('MemorialDay', 'IndependenceDay', 'LaborDay'))::INT AS summer_holiday
FROM calendar GROUP BY week_id HAVING count(*) = 7;

-- A product counts as on sale in a store from its first week with a price.
CREATE OR REPLACE TABLE weekly AS
WITH sold AS (
    SELECT item_id, dept_id, cat_id, store_id, state_id, week_id, sum(units) AS units, count(*) AS days
    FROM daily GROUP BY ALL
)
SELECT s.item_id, s.dept_id, s.cat_id, s.store_id, s.state_id, w.week_no, w.week_start,
       s.units, p.price, s.units * p.price AS revenue
FROM sold s
JOIN weeks w USING (week_id)
JOIN prices p USING (store_id, item_id, week_id)
WHERE s.days = 7;
