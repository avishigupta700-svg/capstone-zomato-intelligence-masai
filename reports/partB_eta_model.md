# Delivery time at checkout

## Checkout estimate

Predict delivery_time_min with minimum RMSE in minutes. Baseline predicts the training mean. Test baseline 14.750, selected Lasso 5.576. Reduction 62.2% against a 30% target. A typical absolute error is 4.15 minutes.

## Feature availability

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

Frequency counts use the full training split and no target labels. The saved feature step retains those counts. Unknown restaurant IDs map to zero. Historical lookup values come from the versioned restaurant table.

## Model selection

| model                            | params_json                                                                    |   cv_rmse_mean |   val_rmse |
|:---------------------------------|:-------------------------------------------------------------------------------|---------------:|-----------:|
| ElasticNet                       | {"alpha": 0.0007196856730011522}                                               |         5.417  |     5.4206 |
| Lasso                            | {"alpha": 0.005179474679231213}                                                |         5.4151 |     5.4154 |
| Linear                           | {}                                                                             |         5.4172 |     5.4227 |
| RandomForest                     | {"trees": 65, "depth": 14, "leaf": 5}                                          |         5.8651 |     5.8226 |
| Ridge                            | {"alpha": 1.9306977288832496}                                                  |         5.4172 |     5.4216 |
| XGBoost                          | {"subsample": 0.8, "n_estimators": 140, "max_depth": 3, "learning_rate": 0.08} |         5.5397 |     5.5105 |
| XGBoost early-stop configuration | {"n_estimators": 149, "max_depth": 3, "learning_rate": 0.07}                   |         5.543  |     5.5486 |
| kNN                              | {"k": 15}                                                                      |         7.393  |     7.3157 |

All runs are in experiments/experiment_log.csv. Five training folds select family hyperparameters. Final selection uses the same 20% training holdout across candidates. Only the selected pipeline receives final test metrics in the log.

## Nearest neighbours

| params_json   |   cv_rmse_mean |
|:--------------|---------------:|
| {"k": 3}      |         8.1366 |
| {"k": 5}      |         7.7368 |
| {"k": 7}      |         7.5483 |
| {"k": 9}      |         7.4621 |
| {"k": 11}     |         7.4196 |
| {"k": 13}     |         7.3937 |
| {"k": 15}     |         7.393  |
| {"k": 17}     |         7.4038 |
| {"k": 19}     |         7.4063 |
| {"k": 21}     |         7.4263 |
| {"k": 23}     |         7.4453 |
| {"k": 25}     |         7.4676 |
| {"k": 27}     |         7.4868 |
| {"k": 29}     |         7.5021 |
| {"k": 31}     |         7.517  |

## Linear terms and identifiability

Rank including intercept 30/30. weather_heavy_rain: +14.04 minutes versus clear within weather, other inputs held fixed. distance_km: +11.00 minutes per one training standard deviation, other inputs held fixed. weather_rain: +5.96 minutes versus clear within weather, other inputs held fixed. Lasso zeroed 6 coefficients: rating, hour_sin, city_Pune, payment_mode_cod, payment_mode_wallet, cuisine_Pizza. L1 shrinkage can remove a term exactly; L2 continuously shrinks its magnitude. A zero dummy has the same fitted contribution as its baseline.

## Tree evidence

Forest OOB R² 0.8344, validation R² 0.8344. XGBoost best zero-based iteration 148. Impurity credits split reductions, while permutation measures validation loss after disrupting a feature. Correlated inputs can split the credit.

| feature       |   importance |
|:--------------|-------------:|
| distance_km   |     0.6702   |
| avg_prep_min  |     0.12898  |
| rain_distance |     0.058022 |
| rider_load    |     0.030237 |
| peak          |     0.023617 |

| feature       |   importance |
|:--------------|-------------:|
| distance_km   |      9.8715  |
| avg_prep_min  |      2.8412  |
| rain_distance |      1.3742  |
| rider_load    |      0.71713 |
| peak          |      0.68061 |

## Test residuals

Actual minus predicted mean 0.003, SD 5.577. Bands are ≤3 km, (3, 7] km and >7 km.

| city      |   n |   RMSE |   residual_SD |
|:----------|----:|-------:|--------------:|
| Bengaluru | 518 | 5.2901 |        5.2952 |
| Delhi     | 450 | 5.4718 |        5.4764 |
| Hyderabad | 426 | 5.4256 |        5.4318 |
| Mumbai    | 525 | 5.4164 |        5.4192 |
| Pune      | 473 | 6.2478 |        6.2469 |

| band             |    n |    RMSE |   residual_SD |
|:-----------------|-----:|--------:|--------------:|
| distance missing |   91 | 14.13   |       14.117  |
| long             |  330 |  6.3038 |        6.3059 |
| medium           | 1021 |  4.9533 |        4.9482 |
| short            |  950 |  4.3582 |        4.3603 |

Residual SD changes from 4.36 minutes on short trips to 6.31 on long trips. Largest band RMSE occurs for distance missing. Show a wider ETA range there. Synthetic travel patterns limit transfer to real cities.

## Saved pipeline

3330 bytes, SHA-256 8457a79aa2527cbb8e8512bd3ba3a1e1e218ac91d0fad2ed0561ff9f0040f51c. Load only trusted model files.

## Calibrated delivery ranges

Five shuffled folds (seed 42) give one out-of-fold absolute error for each of the 9,568 training orders. Each fold fits its own restaurant counts and preprocessing. Within each distance group the radius is the error at rank ceil(0.90 × (n + 1)). The saved point model predicts the test orders for the coverage audit.

| Distance | Calibration orders | Radius (min) | Test orders | Inside range | Coverage |
|---|---:|---:|---:|---:|---:|
| short | 3732 | 7.48 | 950 | 866 | 91.2% |
| medium | 4108 | 8.36 | 1021 | 912 | 89.3% |
| long | 1340 | 9.61 | 330 | 285 | 86.4% |
| unknown | 388 | 17.80 | 91 | 80 | 87.9% |

Overall coverage was 2,143 of 2,392 test orders (89.6%).
