-- Which products earn the model's saving? Products are ranked on the year BEFORE the test year,
-- so a store could draw up the same list in advance.
-- Class A: the best sellers that bring in the first 80% of a store's sales. B: the next 15%. C: the rest.
CREATE OR REPLACE TABLE product_class AS
WITH year_before AS (
    SELECT item_id, store_id, round(sum(revenue), 2) AS revenue, avg((units = 0)::INT) AS zero_weeks
    FROM weekly WHERE week_no BETWEEN 174 AND 225
    GROUP BY ALL
), ranked AS (
    SELECT *,
           sum(revenue) OVER (PARTITION BY store_id ORDER BY revenue DESC, item_id) / sum(revenue) OVER (PARTITION BY store_id) AS running_share,
           row_number() OVER (PARTITION BY store_id ORDER BY revenue DESC, item_id) AS store_rank,
           count(*) OVER (PARTITION BY store_id) AS store_products
    FROM year_before
)
SELECT item_id, store_id, store_rank, store_products,
       CASE WHEN running_share - revenue / sum(revenue) OVER (PARTITION BY store_id) < 0.80 THEN 'A'
            WHEN running_share - revenue / sum(revenue) OVER (PARTITION BY store_id) < 0.95 THEN 'B' ELSE 'C' END AS sales_class,
       CASE WHEN zero_weeks <= 0.10 THEN 'sells almost every week' ELSE 'has gaps' END AS pattern
FROM ranked;

-- One row per product and store, with both rules side by side
CREATE OR REPLACE TABLE product_saving AS
SELECT c.item_id, c.store_id, c.dept_id,
       coalesce(k.sales_class, 'New') AS sales_class,       -- not on sale in the year before
       coalesce(k.pattern, 'new product') AS pattern,
       k.store_rank / k.store_products AS rank_share,
       sum(c.cost_missed + c.cost_holding) FILTER (rule = 'textbook') AS rule_cost,
       sum(c.cost_missed + c.cost_holding) FILTER (rule = 'model') AS model_cost,
       rule_cost - model_cost AS saving
FROM 'data/build/product_costs.parquet' c
LEFT JOIN product_class k USING (item_id, store_id)
GROUP BY ALL;

COPY (
    WITH sales AS (
        SELECT item_id, store_id, sum(revenue) AS revenue FROM weekly WHERE week_no BETWEEN 226 AND 277 GROUP BY ALL
    )
    SELECT sales_class, pattern, count(*) AS product_store_pairs,
           round(sum(revenue) / (SELECT sum(revenue) FROM product_saving JOIN sales USING (item_id, store_id)), 4) AS share_of_sales,
           round(sum(rule_cost)) AS variation_rule_cost, round(sum(model_cost)) AS model_cost, round(sum(saving)) AS saving,
           round(sum(saving) / (SELECT sum(saving) FROM product_saving), 4) AS share_of_saving,
           round(sum(saving) / count(*), 2) AS saving_per_pair
    FROM product_saving JOIN sales USING (item_id, store_id)
    GROUP BY ROLLUP (sales_class, pattern)              -- empty pattern = whole class, both empty = all products
    ORDER BY sales_class NULLS LAST, pattern NULLS LAST
) TO 'results/saving_by_class.csv' (HEADER);

-- If the model were used only for the best sellers of each store, how much of the saving would remain?
COPY (
    SELECT cut AS top_share_of_products, count(*) FILTER (rank_share <= cut) AS product_store_pairs,
           round(sum(saving) FILTER (rank_share <= cut)) AS saving,
           round(sum(saving) FILTER (rank_share <= cut) / sum(saving), 4) AS share_of_saving
    FROM product_saving, (SELECT unnest([0.05, 0.10, 0.20, 0.30, 0.50, 1.00]) AS cut)
    GROUP BY cut ORDER BY cut
) TO 'results/saving_by_rank.csv' (HEADER);
