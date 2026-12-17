# Business results

Source: `analysis.sql`. At most 25 rows are kept per query.

## Q1: Overall order and revenue KPIs

```
 total_orders  total_revenue  average_order_value
        96470    13220248.93               137.04
```

## Q2: Revenue by month

```
order_month  monthly_revenue
    2016-09           134.97
    2016-10         40325.11
    2016-12            10.90
    2017-01        111798.36
    2017-02        234223.40
    2017-03        359198.85
    2017-04        340669.68
    2017-05        489159.25
    2017-06        421923.37
    2017-07        481604.52
    2017-08        554699.70
    2017-09        607399.67
    2017-10        648247.65
    2017-11        987648.07
    2017-12        726033.19
    2018-01        924645.00
    2018-02        826437.13
    2018-03        953356.25
    2018-04        973534.09
    2018-05        977544.69
    2018-06        855591.97
    2018-07        867486.47
    2018-08        838576.64
```

## Q3: Month-over-month revenue growth using LAG

```
order_month  monthly_revenue  mom_growth_pct
    2016-09           134.97               —
    2016-10         40325.11        29777.09
    2016-12            10.90               —
    2017-01        111798.36      1025573.03
    2017-02        234223.40          109.51
    2017-03        359198.85           53.36
    2017-04        340669.68           -5.16
    2017-05        489159.25           43.59
    2017-06        421923.37          -13.75
    2017-07        481604.52           14.15
    2017-08        554699.70           15.18
    2017-09        607399.67            9.50
    2017-10        648247.65            6.73
    2017-11        987648.07           52.36
    2017-12        726033.19          -26.49
    2018-01        924645.00           27.36
    2018-02        826437.13          -10.62
    2018-03        953356.25           15.36
    2018-04        973534.09            2.12
    2018-05        977544.69            0.41
    2018-06        855591.97          -12.48
    2018-07        867486.47            1.39
    2018-08        838576.64           -3.33
```

## Q4: Top 10 product categories by revenue

```
             category  total_revenue
        health_beauty     1233131.72
        watches_gifts     1165898.98
       bed_bath_table     1023434.76
       sports_leisure      954673.55
computers_accessories      888613.62
      furniture_decor      711927.69
           housewares      615628.69
           cool_stuff      610204.10
                 auto      578849.35
                 toys      471097.49
```

## Q5: Late delivery percentage by state

```
customer_state  total_orders  late_orders  late_delivery_pct
            AL           397           85              21.41
            MA           717          125              17.43
            SE           335           51              15.22
            PI           476           66              13.87
            CE          1279          176              13.76
            RR            41            5              12.20
            BA          3256          396              12.16
            RJ         12350         1495              12.11
            PA           946          106              11.21
            ES          1995          214              10.73
            PB           517           54              10.44
            TO           274           27               9.85
            MS           701           68               9.70
            PE          1593          153               9.60
            RN           474           44               9.28
            SC          3546          291               8.21
            GO          1957          128               6.54
            RS          5344          325               6.08
            MT           886           53               5.98
            DF          2080          118               5.67
            MG         11354          519               4.57
            SP         40494         1820               4.49
            PR          4923          199               4.04
            AC            80            3               3.75
            AP            67            2               2.99
```

(first 25 rows shown, more exist)

## Q6: Average review score — late vs on-time delivery

```
delivery_status  total_orders  average_review_score
        On-Time         89443                  4.29
           Late          6381                  2.27
```

## Q7: Top 5 products per category by revenue

```
                  category                       product_id  total_revenue  product_rank
agro_industry_and_commerce 11250b0d4b709fee92441c5f34122aed        9111.00             1
agro_industry_and_commerce 423a6644f0aa529e8828ff1f91003690        8043.00             2
agro_industry_and_commerce 672e757f331900b9deea127a2a7b79fd        6885.00             3
agro_industry_and_commerce c183fd5d2abf05873fa6e1014ed9e06c        5934.60             4
agro_industry_and_commerce 2b69866f22de8dad69c976771daba91c        2990.00             5
          air_conditioning 12485f9cdebb6ca179826ede539554ad        3899.91             1
          air_conditioning 83ca77d87b187321faaee535adbce26c        2469.85             2
          air_conditioning 0e34187d4312b97b5e698836d28ed040        2193.00             3
          air_conditioning e932008cf0ea7c93a077dd8d7e5f49eb        1855.00             4
          air_conditioning ccb162ed569f47d83f62aebd5700d7ad        1807.00             5
                       art 4fe644d766c7566dbc46fb851363cb3b       10603.83             1
                       art 1bdf5e6731585cf01aa8169c7028d6ad        6499.00             2
                       art cbf96c04205dc933b89e025748c2a057         487.50             3
                       art 4c6aedb2bfbcb47f59db757dfc22c607         438.00             4
                       art 986c47683f9e701e110a0cc525dfac87         340.00             5
     arts_and_craftmanship b9976e9c22fb1540bd71d1bcd2989475         641.45             1
     arts_and_craftmanship 6bb18295cc019bf3b6dc7c773411d530         289.49             2
     arts_and_craftmanship 43506d2b6b5e0535079f88c7dc51c4de         238.00             3
     arts_and_craftmanship ec90895370885d025efeb8e72e7fa699         129.90             4
     arts_and_craftmanship 43f224fb79bae5b22585eb868fe3b84b          99.80             5
                     audio 13db47eae724e2848e12b71a617a3a41       12992.65             1
                     audio 9bfc55df037ce3ac01bfd84781adf7e5        9441.94             2
                     audio db5efde3ad0cc579b130d71c4b2db522        9425.78             3
                     audio dca8cbb1c9d8a2db0fbc0c36b8d1a7bc        2501.00             4
                     audio e6b6e13cf71449a457269f425b89dc74        1987.90             5
```

(first 25 rows shown, more exist)

## Q8: Revenue by RFM customer segment

```
             segment  customers  total_revenue  average_customer_revenue
        New / Recent      36112     5066033.20                    140.29
At Risk (High Value)      14433     4038878.40                    279.84
     Needs Attention      18047     2345987.80                    129.99
            Inactive      22954     1289707.29                     56.19
           Champions        931      305122.29                    327.74
               Loyal        873      174519.95                    199.91
```
