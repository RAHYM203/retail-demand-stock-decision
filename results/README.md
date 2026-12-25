# Result files

Written by the scripts in `src/` and `sql/`. In the files, `cover` is a fixed number of weeks of stock, `textbook` is safety stock from past variation, and `model` is the LightGBM forecast.

| File | What it holds |
|---|---|
| `headline.json` | Rounded figures quoted in the README, memo and findings |
| `forecast_value.csv` | Yearly cost of each rule and what the model saves, for every case tested |
| `value_by_step.csv` | What the variation rule, the model and faster delivery each save |
| `stock_plan.csv` | Best target per department, rule and spoilage rate |
| `cost_curve.csv` | Cost of every target, from too little to too much |
| `unit_costs.csv` | Cost of one missed, spare or spoiled unit |
| `simple_rules.csv` | The 18 versions of the simple rules and the ones chosen |
| `second_year.csv` | The same comparison one year earlier |
| `cost_mix.csv`, `cost_mix_targets.csv` | The savings and cheapest targets when each department has its own random costs |
| `finer_steps.csv` | The model's saving with finer steps between the settings |
| `formula_check.csv` | Best target from the standard formula and from a simulation on invented demand |
| `saving_by_class.csv`, `saving_by_rank.csv` | Which products bring in the model's saving |
| `forecast_accuracy.csv`, `forecast_error_by_week.csv` | Forecast error by department, sales speed and week |
| `forecast_calibration.csv` | How often demand stayed under each forecast level |
| `feature_importance.csv` | What the model uses most |
| `suspected_stockouts.csv` | Unusual runs of zero sales by department |
| `data_audit.csv`, `department_profile.csv` | Checks on the data and size of each department |
| `assumptions.json`, `source_manifest.csv` | Cost assumptions, and source and checksum of the raw files |
