# Business results

Source: `retention.sql`. At most 25 rows are kept per query.

## Q40: What share of buyers and sales comes from each purchase frequency?

```
 frequency  customers     revenue  customer_pct  sales_pct
         1      90549 12491840.18        96.999     94.490
         2       2573   631274.90         2.756      4.775
         3        181    65974.42         0.194      0.499
         4         28    18946.73         0.030      0.143
         5          9     5616.54         0.010      0.042
         6          5     2600.66         0.005      0.020
         7          3     2280.02         0.003      0.017
         9          1     1000.85         0.001      0.008
        15          1      714.63         0.001      0.005
```

## Q41: How much monthly revenue comes from previously acquired customers?

```
order_month buyer_type  customers   revenue
    2016-09        New          1    134.97
    2016-10        New        262  40325.11
    2016-12        New          1     10.90
    2017-01        New        717 111787.46
    2017-01  Returning          1     10.90
    2017-02        New       1628 234147.28
    2017-02  Returning          2     76.12
    2017-03        New       2503 358681.06
    2017-03  Returning          5    517.79
    2017-04        New       2256 338637.93
    2017-04  Returning         18   2031.75
    2017-05        New       3450 484779.53
    2017-05  Returning         28   4379.72
    2017-06        New       3037 416935.13
    2017-06  Returning         39   4988.24
    2017-07        New       3752 475042.39
    2017-07  Returning         50   6562.13
    2017-08        New       4057 546021.77
    2017-08  Returning         57   8677.93
    2017-09        New       4004 597783.07
    2017-09  Returning         79   9616.60
    2017-10        New       4328 636772.38
    2017-10  Returning         89  11475.27
    2017-11        New       7059 972496.76
    2017-11  Returning        123  15151.31
```

(first 25 rows shown, more exist)

## Q42: How long do observed repeat buyers wait between purchases?

```
 purchase_number  buyers  returned  mean_days_to_next
               1   93350      2801              81.20
               2    2801       228              62.75
               3     228        47              60.64
               4      47        19              61.16
               5      19        10              63.60
               6      10         5              44.60
               7       5         2              16.00
               8       2         2              93.50
               9       2         1               1.00
              10       1         1              43.00
              11       1         1              19.00
              12       1         1              15.00
              13       1         1              11.00
              14       1         1               2.00
              15       1         0                  —
```

## Q43: What fraction of each acquisition cohort was active in each subsequent month?

```
 cohort order_month  cohort_size  active  retention  revenue
2016-09     2016-09            1       1        1.0   134.97
2016-09     2016-10            1       0        0.0     0.00
2016-09     2016-11            1       0        0.0     0.00
2016-09     2016-12            1       0        0.0     0.00
2016-09     2017-01            1       0        0.0     0.00
2016-09     2017-02            1       0        0.0     0.00
2016-09     2017-03            1       0        0.0     0.00
2016-09     2017-04            1       0        0.0     0.00
2016-09     2017-05            1       0        0.0     0.00
2016-09     2017-06            1       0        0.0     0.00
2016-09     2017-07            1       0        0.0     0.00
2016-09     2017-08            1       0        0.0     0.00
2016-09     2017-09            1       0        0.0     0.00
2016-09     2017-10            1       0        0.0     0.00
2016-09     2017-11            1       0        0.0     0.00
2016-09     2017-12            1       0        0.0     0.00
2016-09     2018-01            1       0        0.0     0.00
2016-09     2018-02            1       0        0.0     0.00
2016-09     2018-03            1       0        0.0     0.00
2016-09     2018-04            1       0        0.0     0.00
2016-09     2018-05            1       0        0.0     0.00
2016-09     2018-06            1       0        0.0     0.00
2016-09     2018-07            1       0        0.0     0.00
2016-09     2018-08            1       0          —     0.00
2016-10     2016-10          262     262        1.0 40325.11
```

(first 25 rows shown, more exist)

## Q44: How concentrated is observed spending across customers?

```
 decile  customers    revenue  share_pct
      1       9335 5433695.58      41.10
      2       9335 2052023.49      15.52
      3       9335 1462744.09      11.06
      4       9335 1145733.23       8.67
      5       9335  920103.99       6.96
      6       9335  730067.81       5.52
      7       9335  564296.05       4.27
      8       9335  433856.55       3.28
      9       9335  303650.24       2.30
     10       9335  174077.90       1.32
```
