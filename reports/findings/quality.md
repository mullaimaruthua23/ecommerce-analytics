# Quality controls

Zero is the comparison point for source exceptions, including intentional scope exclusions. WARN means investigate or retain with the documented treatment. FAIL blocks publication.

| check                       |   expected |     actual | severity   | status   | impact                     | action                                 |
|:----------------------------|-----------:|-----------:|:-----------|:---------|:---------------------------|:---------------------------------------|
| Schema, keys and references |          0 |          0 | critical   | PASS     | Ambiguous joins            | Reject invalid extracts before loading |
| Order ledger                |      99441 |      99441 | critical   | PASS     | Lost orders                | Inspect exclusion ledger               |
| Other statuses              |          0 |       2963 | source     | WARN     | Outside delivered scope    | Report separately                      |
| Missing delivery date       |          0 |          8 | source     | WARN     | Excluded from outcomes     | Recover timestamp                      |
| Delivered without items     |          0 |          0 | source     | PASS     | Missing sales              | Trace line feed                        |
| Missing promised date       |          0 |          0 | source     | PASS     | Unknown SLA                | Exclude from rate and model            |
| Missing review              |          0 |        646 | source     | WARN     | Possible response bias     | Use reviewed denominator               |
| Extra review joins          |          0 |        551 | source     | WARN     | Repeated sales             | Average scores before join             |
| Unknown category            |          0 |       1559 | source     | WARN     | Unallocated mix            | Keep sales and review mapping          |
| Pickup before purchase      |          0 |        166 | source     | WARN     | Unreliable transit time    | Avoid carrier duration                 |
| Delivery before pickup      |          0 |         23 | source     | WARN     | Impossible sequence        | Inspect carrier feed                   |
| Payment gap > 1 cent        |          0 |        303 | source     | WARN     | Sales differ from receipts | Investigate settlement records         |
| Payments compared           |      99441 |      98665 | source     | WARN     | Unmatched orders           | Restrict gap to matched records        |
| Net payment gap (cents)     |          0 |     287039 | source     | WARN     | Cash reconciliation gap    | Retain item pricing                    |
| Orders sales (cents)        | 1322024893 | 1322024893 | critical   | PASS     | Inflated or lost sales     | Block publication                      |
| Items sales (cents)         | 1322024893 | 1322024893 | critical   | PASS     | Inflated or lost sales     | Block publication                      |
| Customers sales (cents)     | 1322024893 | 1322024893 | critical   | PASS     | Inflated or lost sales     | Block publication                      |
