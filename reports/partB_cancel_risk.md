# Cancellation decisions at checkout

## Rare positive class

Cancelled = 1. Train 626 positives / 8942 negatives. Test 157 positives / 2235 negatives. Never-cancel accuracy 0.9344, no-skill average precision 0.0656. Accuracy rewards predicting the majority. ROC-AUC gives many negatives equal influence, while average precision summarises precision across positive-class recall.

## Leakage audit

| Raw field | Use at checkout |
|---|---|
| order_id, customer_id | Exclude identifiers. |
| order_ts | Derive cyclic time and peak flag. |
| restaurant_id | Join restaurant attributes and map to training frequency. Unseen IDs receive zero. |
| prep_time_min | Exclude realised kitchen time. Use historical restaurant average. |
| rider_load | Assume dispatch exposes its current assignment count at checkout. |
| delivery_time_min, cancelled, refund_issued | Exclude all three outcomes. They occur after checkout. |
| city, items, order_value_inr, distance_km, weather, payment_mode, promo_used | Checkout inputs. |
| is_value_outlier | Exclude the Part A audit flag. |

Using only refund and actual delivery time produces test ROC-AUC 0.99750. Neither outcome exists at checkout.

## Logistic operating points

| model    |   threshold |   TN |   FP |   FN |   TP |   precision |   recall |      F1 |   cost_per_1000 |
|:---------|------------:|-----:|-----:|-----:|-----:|------------:|---------:|--------:|----------------:|
| default  |         0.5 | 2229 |    6 |  142 |   15 |     0.71429 | 0.095541 | 0.16854 |          7161.4 |
| weighted |         0.5 | 1658 |  577 |   40 |  117 |     0.16859 | 0.74522  | 0.27497 |          5625   |

|   order_id |   probability |   label |
|-----------:|--------------:|--------:|
| 1.0038e+05 |     0.02132   |       0 |
| 1.0504e+05 |     0.22678   |       0 |
| 1.0527e+05 |     0.0095612 |       0 |
| 1.0471e+05 |     0.0075495 |       0 |
| 1.0162e+05 |     0.53487   |       1 |

Confusion-derived precision, recall and F1 agree with library values.

## Five-fold training comparison

| approach          |   precision |   recall |       F1 |   PR_AUC |   ROC_AUC |    PR_SD |
|:------------------|------------:|---------:|---------:|---------:|----------:|---------:|
| XGBoost           |     0.16302 | 0.66612  | 0.2617   |  0.26359 |   0.78255 | 0.03104  |
| Logistic          |     0.5106  | 0.051098 | 0.092387 |  0.26013 |   0.77947 | 0.034389 |
| Weighted forest   |     0.24938 | 0.36592  | 0.29608  |  0.24828 |   0.77508 | 0.036204 |
| SMOTE logistic    |     0.15331 | 0.68858  | 0.25071  |  0.24768 |   0.7747  | 0.029995 |
| Weighted logistic |     0.15102 | 0.68217  | 0.2472   |  0.24692 |   0.77684 | 0.030195 |

XGBoost wins by mean average precision. Margin over runner-up 0.00345, compared with winning fold SD 0.03104. The difference is smaller than fold variation. SMOTE only sees the training rows of each fold.

## Pruning

| max_depth   |   leaf |   train_AP |   test_AP |       gap |
|:------------|-------:|-----------:|----------:|----------:|
| None        |      1 |    1       |  0.078554 | 0.92145   |
| 4           |     25 |    0.21357 |  0.21019  | 0.0033855 |

Root Gini 0.122292 equals the fitted impurity. Pruning changes the train–test gap from 0.921 to 0.003.

```text
|--- distance_km <= 1.52
|   |--- payment_mode_cod <= 0.50
|   |   |--- order_value_inr <= 0.02
|   |   |   |--- rider_load <= 0.36
|   |   |   |   |--- class: 0
|   |   |   |--- rider_load >  0.36
|   |   |   |   |--- class: 0
|   |   |--- order_value_inr >  0.02
|   |   |   |--- rider_load <= 1.07
|   |   |   |   |--- class: 0
|   |   |   |--- rider_load >  1.07
|   |   |   |   |--- class: 0
|   |--- payment_mode_cod >  0.50
|   |   |--- rider_load <= 1.78
|   |   |   |--- order_value_inr <= 0.05
|   |   |   |   |--- class: 0
|   |   |   |--- order_value_inr >  0.05
|   |   |   |   |--- class: 0
|   |   |--- rider_load >  1.78
|   |   |   |--- order_value_inr <= -0.07
|   |   |   |   |--- class: 0
|   |   |   |--- order_value_inr >  -0.07
|   |   |   |   |--- class: 1
|--- distance_km >  1.52
|   |--- rider_load <= 0.36
|   |   |--- payment_mode_cod <= 0.50
|   |   |   |--- order_value_inr <= -0.00
|   |   |   |   |--- class: 0
|   |   |   |--- order_value_inr >  -0.00
|   |   |   |   |--- class: 0
|   |   |--- payment_mode_cod >  0.50
|   |   |   |--- order_value_inr <= -0.16
|   |   |   |   |--- class: 0
|   |   |   |--- order_value_inr >  -0.16
|   |   |   |   |--- class: 0
|   |--- rider_load >  0.36
|   |   |--- order_value_inr <= -0.27
|   |   |   |--- class: 0
|   |   |--- order_value_inr >  -0.27
|   |   |   |--- cuisine_Pizza <= 0.50
|   |   |   |   |--- class: 0
|   |   |   |--- cuisine_Pizza >  0.50
|   |   |   |   |--- class: 0

```

## Cost at deployment threshold

OOF cost is 120 INR per missed cancellation and 15 INR per false alarm. The minimum across 91 thresholds was at 0.56. The full sweep is in experiments/cancel_cost_sweep.csv. Test average precision 0.34395.

|   threshold |   TN |   FP |   FN |   TP |   precision |   recall |      F1 |   cost_per_1000 |
|------------:|-----:|-----:|-----:|-----:|------------:|---------:|--------:|----------------:|
|        0.56 | 1866 |  369 |   54 |  103 |     0.21822 |  0.65605 | 0.3275  |            5023 |
|        0.5  | 1712 |  523 |   44 |  113 |     0.17767 |  0.71975 | 0.28499 |            5487 |

## XGBoost explanations

| feature          |   mean absolute SHAP |
|:-----------------|---------------------:|
| rider_load       |              0.39547 |
| distance_km      |              0.37411 |
| payment_mode_cod |              0.37088 |
| order_value_inr  |              0.35848 |
| promo_used       |              0.18416 |

| risk    |   order |      base |   margin | three signed contributions                                             | interpretation                                        |
|:--------|--------:|----------:|---------:|:-----------------------------------------------------------------------|:------------------------------------------------------|
| highest |  107570 | 0.0003773 |   2.5279 | distance_km +0.672, weather_heavy_rain +0.600, payment_mode_cod +0.480 | distance_km raises this order's model score most.     |
| middle  |  102863 | 0.0003773 |  -0.7074 | order_value_inr -0.516, rider_load +0.342, payment_mode_cod -0.279     | order_value_inr lowers this order's model score most. |
| lowest  |  110665 | 0.0003773 |  -2.9908 | rider_load -0.816, promo_used -0.593, distance_km -0.586               | rider_load lowers this order's model score most.      |

Explanations describe the XGBoost candidate. Contributions sum with the base value to the log-odds margin within 1e-4.

## Saved classifier

XGBoost, 27697 bytes, SHA-256 445ba1604a1f017890a5c4b349a5681242d03cad01162c8370c96b1ef9232198.
