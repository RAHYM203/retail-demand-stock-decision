# Decisions

| Decision | Reason |
|---|---|
| Weekly, not daily | The manager orders weekly, so the forecast has to cover the order period. Shelves that empty and refill within a week are not visible |
| No M5 competition score | The competition scored daily forecasts for 28 days. This project forecasts two-week totals, so the scores can't be compared |
| All 30,490 pairs | Using all of them avoids having to justify a sample |
| Years | Weeks 174 to 225 choose the settings, weeks 226 to 277 give the results. The first 8 weeks of the replay are left out while stock settles |
| One model per year | Each model is trained on the two years before the year it predicts and is not retrained during it. Retraining more often would probably help a little |
| 900,000 training rows per model | A random sample of about 3 million possible rows, to keep the rebuild near half an hour |
| Planned prices are known | Retailers set their own prices. Without price features the error rises only from 29.2% to 29.4% |
| Same tuning for every rule | Each rule chooses from 13 settings per department on the earlier year. The simple rules also choose how many past weeks to use, from the options in `results/simple_rules.csv` |
| The variation rule is the main opponent | It is a standard method and the cheapest simple rule on the tuning year. Beating only a fixed number of weeks would make the model look too good |
| 40% of missed sales lost | It is the published figure and the cautious choice, since it makes extra stock look less valuable |
| Leftover stock counted at week end | Stock sold during the week is needed under every rule and does not change the comparison |

## Changed after seeing results
The first run hit the lowest stock target when spoilage was high, so I added targets below 50%. Spoilage rates now go in steps of 1% up to 5%, because that is where the advice changes. The first grid went up to 75% in large steps.

The biggest change was to the simple rules. They first used an 8-week average and 26 weeks of variation, and nothing had been compared. Choosing these on the tuning year gave a 4-week average and 52 weeks of variation, and cut the model's saving by $6K, to $29K.

Orthodox Easter was first counted as Easter, which marked a second week in most years. Only Easter counts now. The model's yearly cost moved by less than 0.1%.
