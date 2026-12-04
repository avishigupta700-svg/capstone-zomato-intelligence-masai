# Delivery-time model card

## Intended use

Checkout estimate in minutes for synthetic orders across five cities. Show a range where routes or conditions are uncertain.

## Training

9568 orders; split seed 42. Training SHA-256 00e17bb4d25310fac693d2bebc54a64cba72cacb88742595b17b18d3ea43919d. Fitted Lasso.

## Held-out evaluation

RMSE 5.5762, MAE 4.1455.

| city      |   n |   RMSE |    MAE |
|:----------|----:|-------:|-------:|
| Bengaluru | 518 | 5.2901 | 4.1074 |
| Delhi     | 450 | 5.4718 | 4.0275 |
| Hyderabad | 426 | 5.4256 | 3.8614 |
| Mumbai    | 525 | 5.4164 | 4.085  |
| Pune      | 473 | 6.2478 | 4.6224 |

## Limits and ethics

Current rider load is assumed available. Missing distance raises uncertainty. Validate with real route and time-period data before making delivery promises or using estimates to assess workers.
