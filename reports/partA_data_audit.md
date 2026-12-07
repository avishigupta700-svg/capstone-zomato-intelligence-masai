# Order data audit

## Cleaning and split

| stage                        |   rows |   missing_cells |
|:-----------------------------|-------:|----------------:|
| Raw                          |  12400 |            1245 |
| Remove exact duplicates      |  12000 |            1200 |
| Standardise city and weather |  12000 |            1440 |
| Parse amounts and dates      |  12000 |            1440 |
| Remove impossible orders     |  11960 |            1437 |
| train                        |   9568 |            1148 |
| test                         |   2392 |             289 |
| train_imputed                |   9568 |               0 |
| test_imputed                 |   2392 |               0 |

Training flags 124, test flags 30. Fences, medians and weather mode are learned on training rows. Extreme baskets are preserved.

## Training data quality

Counts use the original fields of the 9,568 distinct orders assigned to training. The cleaning log above includes impossible orders removed before splitting.

| Dimension    |   Distinct affected rows | Action                                                  |
|:-------------|-------------------------:|:--------------------------------------------------------|
| Accuracy     |                        0 | Remove impossible orders                                |
| Completeness |                     1101 | Decode weather then impute from training                |
| Consistency  |                     3550 | Standardise city and parse both timestamps and currency |
| Timeliness   |                        0 | Validate the reporting window                           |

## City and weather

| city      | weather    |   mean_eta |   orders |   cancel_rate |
|:----------|:-----------|-----------:|---------:|--------------:|
| Bengaluru | clear      |     51.683 |     1332 |      0.059309 |
| Bengaluru | heavy_rain |     65.616 |      140 |      0.16429  |
| Bengaluru | rain       |     57.988 |      420 |      0.052381 |
| Delhi     | clear      |     51.388 |     1304 |      0.052147 |
| Delhi     | heavy_rain |     64.714 |      149 |      0.13423  |
| Delhi     | rain       |     57.213 |      409 |      0.046455 |
| Hyderabad | clear      |     51.418 |     1249 |      0.056845 |
| Hyderabad | heavy_rain |     65.839 |      119 |      0.11765  |
| Hyderabad | rain       |     56.65  |      365 |      0.063014 |
| Mumbai    | clear      |     51.495 |     1502 |      0.073236 |
| Mumbai    | heavy_rain |     64.611 |      186 |      0.13441  |
| Mumbai    | rain       |     58.15  |      431 |      0.074246 |
| Pune      | clear      |     51.621 |     1372 |      0.05102  |
| Pune      | heavy_rain |     67.694 |      162 |      0.16049  |
| Pune      | rain       |     57.215 |      428 |      0.056075 |

## Deliveries over 60 minutes (%)

| city      |   percent |
|:----------|----------:|
| Bengaluru |    30.285 |
| Delhi     |    30.72  |
| Hyderabad |    29.198 |
| Mumbai    |    30.109 |
| Pune      |    30.02  |

Independent NumPy masks reproduce both grouped tables within 1e-6.

## Skewness

|          |   delivery_time_min |   order_value_inr |
|:---------|--------------------:|------------------:|
| original |            0.71726  |          10.578   |
| log1p    |           -0.073006 |           0.67405 |

## Top numeric predictor correlations

| index         |   Pearson r |
|:--------------|------------:|
| distance_km   |     0.78201 |
| prep_time_min |     0.37028 |
| rider_load    |     0.19145 |

## Hypothesis tests at 5%

| Test           | H0                                   | H1                                  |    Statistic |         p | Decision                                           |
|:---------------|:-------------------------------------|:------------------------------------|-------------:|----------:|:---------------------------------------------------|
| Shapiro clear  | Normal ETA                           | Non-normal ETA                      |   0.96582    | 2.175e-09 | Distribution departs from normality                |
| Shapiro rain   | Normal ETA                           | Non-normal ETA                      |   0.98234    | 9.232e-06 | Distribution departs from normality                |
| Mann–Whitney U | Same ETA distribution                | Groups differ                       |   5.2165e+06 | 3.27e-65  | Weather groups differ in delivery time             |
| Kruskal–Wallis | No city effect                       | At least one city differs           |   2.9936     | 0.5589    | Insufficient evidence against H0                   |
| Chi-square     | Payment and cancellation independent | Payment and cancellation associated | 182.22       | 2.917e-39 | Observed cancellation share varies by payment mode |

Normality checks determine the subsequent test family. An association cannot establish causation because payment method was not randomly assigned to customers.

## Observed payment counts

| payment_mode   |    0 |   1 |
|:---------------|-----:|----:|
| card           | 1841 |  96 |
| cod            | 1574 | 247 |
| upi            | 4653 | 245 |
| wallet         |  874 |  38 |

## Expected under independence

| payment_mode   |       0 |       1 |
|:---------------|--------:|--------:|
| card           | 1810.3  | 126.73  |
| cod            | 1701.9  | 119.14  |
| upi            | 4577.5  | 320.46  |
| wallet         |  852.33 |  59.669 |

## Mean delivery time

53.917 min. The 95% interval is [53.625, 54.208] min. Across independent repeated samples this procedure covers the population mean about 95% of the time. A Type I error would declare a weather difference where none exists. A Type II error would miss a real difference.
