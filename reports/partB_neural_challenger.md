# Neural challenger

## Design

34 inputs → 64 → 32 → 1 logit. Batch normalisation before ReLU in each hidden layer. Parameter formula (inputs+1)×64 + 65×32 + 33 + 2×(64+32) = 4545, verified by enumeration. Weighted BCE and Adam fit mini-batches of 256. Shared frozen Stage 2 preprocessing uses full training-set statistics. The validation split is stratified.

## Learning curve

|   epoch |    loss |   validation_AP |    lr |
|--------:|--------:|----------------:|------:|
|       1 | 1.2328  |         0.22179 | 0.002 |
|       2 | 1.0718  |         0.25902 | 0.002 |
|       3 | 1.0172  |         0.27793 | 0.002 |
|       4 | 0.98443 |         0.28485 | 0.002 |
|       5 | 0.95234 |         0.27679 | 0.002 |
|       6 | 0.92551 |         0.28291 | 0.002 |
|       7 | 0.90331 |         0.28181 | 0.002 |
|       8 | 0.88233 |         0.275   | 0.002 |
|       9 | 0.85076 |         0.26838 | 0.001 |
|      10 | 0.83053 |         0.27167 | 0.001 |
|      11 | 0.82177 |         0.26664 | 0.001 |
|      12 | 0.81005 |         0.26929 | 0.001 |

Best epoch 4, AP 0.2849. Reloaded weights reproduce its validation logits within 1e-6.

## Decision

| model   |      AP |   threshold |   TN |   FP |   FN |   TP |   precision |   recall |      F1 |   cost_per_1000 |
|:--------|--------:|------------:|-----:|-----:|-----:|-----:|------------:|---------:|--------:|----------------:|
| XGBoost | 0.34395 |        0.56 | 1866 |  369 |   54 |  103 |     0.21822 |  0.65605 | 0.3275  |          5023   |
| MLP     | 0.28709 |        0.69 | 2054 |  181 |   88 |   69 |     0.276   |  0.43949 | 0.33907 |          5549.7 |

XGBoost has the lower measured test cost. The MLP threshold minimises validation cost, while Stage 2 uses out-of-fold cost. Keep the Stage 2 pipeline as the operational baseline: it has explicit preprocessing and simpler operational review. Compare both on future time periods before changing a customer-facing decision.
