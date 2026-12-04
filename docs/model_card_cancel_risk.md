# Cancellation-risk model card

## Intended use

Prioritise supportive contact. A high score must never cancel an order or penalise a courier automatically.

## Training

XGBoost on 9568 synthetic orders. SHA-256 00e17bb4d25310fac693d2bebc54a64cba72cacb88742595b17b18d3ea43919d. Threshold 0.56 came from out-of-fold cost.

## Held-out results

Average precision 0.34395.

|   threshold |   TN |   FP |   FN |   TP |   precision |   recall |     F1 |   cost_per_1000 |
|------------:|-----:|-----:|-----:|-----:|------------:|---------:|-------:|----------------:|
|        0.56 | 1866 |  369 |   54 |  103 |     0.21822 |  0.65605 | 0.3275 |            5023 |

| city      |   orders |   positives |   selection |     TPR |     FPR |   precision |
|:----------|---------:|------------:|------------:|--------:|--------:|------------:|
| Bengaluru |      518 |          33 |     0.2027  | 0.63636 | 0.1732  |     0.2     |
| Delhi     |      450 |          25 |     0.17778 | 0.64    | 0.15059 |     0.2     |
| Hyderabad |      426 |          29 |     0.18779 | 0.68966 | 0.15113 |     0.25    |
| Mumbai    |      525 |          29 |     0.21524 | 0.68966 | 0.1875  |     0.17699 |
| Pune      |      473 |          41 |     0.19873 | 0.63415 | 0.15741 |     0.2766  |

Demographic parity difference 0.0375, equal-opportunity difference 0.0555, min/max selection ratio 0.8260 (above 0.80). Per-city positive counts are small. Pool several future weeks before acting on rate gaps. Human review can catch false alarms but consumes support capacity.

## Limitations

Class weighting affects calibration. Validate the score and contact cost on fresh data. Protect privacy and allow a customer or agent to correct a decision.
