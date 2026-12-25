# What this data can and cannot answer

It can answer how much was sold, at what price, how predictable it was, and how ordering rules would have compared under stated costs.

It cannot answer what Walmart really had in stock, earned, wasted or lost.

| Check | Result | Treatment | Could it change a conclusion? |
|---|---|---|---|
| Size and keys | 59,181,090 daily rows, 30,490 product-store pairs, no duplicates | None needed | No |
| Zeros before launch | 12.3 million rows are dated before the product had a price. No units were sold in them | Removed; they are not demand | Yes, keeping them would make forecasts look better |
| Zeros on sale | 60% of the remaining product-days have no sales | Kept. Weekly totals used, and no percentage error per product | Yes, see the next row |
| Unusual runs of zeros | 41,683 runs, 10% of product-days on sale in the last two years | Kept in the base case. A second run counts them as demand | **Yes.** It turns the model's $29K saving into an $8K loss |
| Holidays | Orthodox Easter is a separate event in the calendar | Not counted as Easter | No |
| Christmas Day | Stores closed: 78 units in five years | Flag for the model; left out of the zero-run check | No |
| Very low prices | 231 weekly rows under $0.10 | Kept. Their value is negligible | No |
| Incomplete last week | Two days, 105,856 units | Dropped | No |
| Price history | No missing weeks after launch | None needed | No |
| New products | Fewer than 8 weeks on sale | Left out of the comparison until week 8 | Slightly: launches are harder to plan than shown here |
| No costs, stock or delivery data | Not in the source | Assumed, with a source and other values tested | **Yes**, for dollar amounts |
| Hidden product names | FOODS_1 to FOODS_3 only | No claim about which foods are fresh | **Yes**, spoilage has to come from the reader |

## How the unusual runs were found
A run is flagged if it has at least 3 zero days, ends with a sale, and has a chance below 1 in 10,000 given the share of zero days in the 56 days before it. The estimate assumes that days are independent, which is not fully true, so treat the count as an upper estimate. The cause is unknown: an empty shelf, a withdrawn product and the end of a season look the same in this data.

## Source
The organisers' own links need a login or a manual download. The files come from a public mirror at a fixed version, and all three are identical to those in a second mirror. The mirror marks the data as "cc" without naming a specific licence, so the raw files are not redistributed here.
