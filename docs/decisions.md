# Decisions

**Weekly orders.** The manager in this project orders once a week, so I forecast two-week totals (the order period with a one-week delivery). This means a shelf that empties and refills within a week is not visible. It also means I can't compare my error with M5 competition scores, which were for daily forecasts over 28 days.

**Tuning and test years.** Settings are chosen on weeks 174 to 225 and the results come from weeks 226 to 277. `src/robustness.py` repeats this one year earlier. The first 8 weeks of the replay don't count, because the stock needs time to settle.

**Training.** Each year has its own model, trained on the two years before it and not retrained during the year. Retraining more often would probably help a little. I used a random sample of 900,000 rows out of about 3 million to keep the rebuild near half an hour.

**Prices.** I assume the planned price is known when the order is placed, since a retailer sets its own prices. Without price features the error goes up from 29.2% to 29.4%.

**Tuning the simple rules.** Every rule picks from 13 settings per department on the tuning year. The simple rules also pick how many past weeks to use (options in `results/simple_rules.csv`). I compare the model mainly with the variation rule, because it was the cheapest simple rule on the tuning year. With finer steps between the settings the model's saving is $28K instead of $29K (`results/finer_steps.csv`), so the choice of steps is not what makes the model look good.

**Missed sales.** 40% of them count as lost. This is the published figure. The other value I tested, 100%, makes extra stock look better.

**Leftover stock** is counted at the end of the week. The stock sold during the week is the same need under every rule.

## Changes after the first results

In the first run the best target was the lowest one I had when spoilage was high, so I added targets below 50%. I also changed the spoilage rates to steps of 1% up to 5%, because the advice changes in that range. The first grid had large steps up to 75%.

The simple rules changed the most. I had set them to an 8-week average and 26 weeks of variation without comparing anything. Tuning gave a 4-week average and 52 weeks of variation, and the model's saving went down by $6K, to $29K.

After a review I checked the simulator against the standard stock formula and added the second test year. I had written that extra stock "no longer pays" at 4% to 5% spoilage. The cost curve is too flat there for such an exact statement, so the text now gives a range of targets. In a second round I gave every department its own random costs (`src/cost_mix.py`), because equal costs were the assumption I trusted least.

I had also counted Orthodox Easter as Easter, which marked a second week in most years. Fixing it moved the model's yearly cost by less than 0.1%.
