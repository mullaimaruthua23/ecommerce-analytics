# Analytical evidence

## Order distribution

|               |    count |   mean |    std |   min |   25% |   50% |    75% |    90% |    95% |    99% |      max |
|:--------------|---------:|-------:|-------:|------:|------:|------:|-------:|-------:|-------:|-------:|---------:|
| revenue       | 96470.00 | 137.04 | 209.05 |  0.85 | 45.90 | 86.50 | 149.90 | 269.00 | 399.00 | 990.00 | 13440.00 |
| freight       | 96470.00 |  22.79 |  21.56 |  0.00 | 13.85 | 17.17 |  24.02 |  39.38 |  54.78 | 104.25 |  1794.96 |
| delivery_days | 96470.00 |  12.50 |   9.56 |  0.00 |  7.00 | 10.00 |  16.00 |  23.00 |  29.00 |  46.00 |   210.00 |
| review_score  | 95824.00 |   4.16 |   1.28 |  1.00 |  4.00 |  5.00 |   5.00 |   5.00 |   5.00 |   5.00 |     5.00 |

Skew makes median basket value a useful companion to AOV. Sales use the sum of item prices.

## Repeat exposure

1,627 out of 69,404 buyers with 90 complete days returned in that period (2.34%). 23,946 are censored. Among observed repeaters the median gap to purchase two was 29 days, including 829 same-day repeats. These can include split baskets. The weighted next-calendar-month return rate was 0.480% (390/81,260). A calendar month is a different window from 30 days.

## RFM sensitivity

|                      | Current | Three-order rule |
|:---------------------|--------:|--------:|
| New / Recent         |   36112 |   36112 |
| Inactive             |   22954 |   22954 |
| Needs Attention      |   18047 |   18047 |
| At Risk (High Value) |   14433 |   14433 |
| Champions            |     931 |     113 |
| Loyal                |     873 |      44 |
| Repeat • two orders  |       0 |    1647 |

The alternative requires three purchases for Loyal or Champions. It removes most buyers in those groups because second purchases are already uncommon. Keep the original two-order threshold and measure third orders separately.

## Rating distribution

|   Order mean |   count |
|-------------:|--------:|
|      1       |    9312 |
|      1.5     |       8 |
|      2       |    2916 |
|      2.5     |      30 |
|      3       |    7915 |
|      3.33333 |       1 |
|      3.5     |      23 |
|      4       |   18868 |
|      4.33333 |       1 |
|      4.5     |      53 |
|      5       |   56697 |

## Do the rating distributions differ?

On time n=89,443, median 5. Late n=6,381, median 1. U=467,426,830.5, two-sided p < 0.001. Probability of superiority 81.90%.

**First purchase per buyer only.** On time n=86,526, median 5. Late n=6,209, median 1. U=440,214,875.5, two-sided p < 0.001. Probability of superiority 81.94%.

A random reviewed on-time order outranks a random reviewed late order with the probability above, giving ties half credit. We use a tie-corrected asymptotic Mann–Whitney test on order means. Multiple reviews can create fractional scores. Repeated buyers violate strict independence in the full comparison, hence the first-order sensitivity analysis. The test compares distributions, not just medians. Review nonresponse, product mix, geography, time and promised lead time can confound the association. No causal attribution follows.

