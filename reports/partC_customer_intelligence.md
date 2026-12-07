# Customers, baskets and restaurants

## Choosing segments

|   K |    WCSS |     Dunn |
|----:|--------:|---------:|
|   2 | 3587    | 0.17405  |
|   3 |  900.64 | 0.33418  |
|   4 |  811.79 | 0.010842 |
|   5 |  741.75 | 0.01377  |
|   6 |  702.15 | 0.028165 |
|   7 |  667.21 | 0.028165 |

Choose three clusters: the large initial drop in WCSS slows after three, and the Dunn separation is strong at this elbow. Dunn uses the minimum between-cluster point distance divided by the maximum within-cluster diameter.

## Customer profiles

|    |   monthly_orders |   avg_order_value_inr |   promo_share |   late_night_share |   customers | segment                    | action                                      |
|---:|-----------------:|----------------------:|--------------:|-------------------:|------------:|:---------------------------|:--------------------------------------------|
|  0 |           5.076  |                647.27 |       0.15012 |           0.4016   |         338 | Late-night premium baskets | Schedule late-night availability reminders. |
|  1 |           3.063  |                280.62 |       0.10084 |           0.054454 |         842 | Occasional small baskets   | Offer low-minimum family meal bundles.      |
|  2 |           9.0079 |                421.31 |       0.45079 |           0.097419 |         620 | Frequent promo users       | Test a repeat-order coupon with a holdout.  |

## PCA

|   component |   variance ratio |
|------------:|-----------------:|
|           1 |         0.53411  |
|           2 |         0.40457  |
|           3 |         0.033699 |
|           4 |         0.027622 |

3 components retain 95% of variance. Projected centroids:

|    |     PC1 |       PC2 |
|---:|--------:|----------:|
|  0 |  1.434  |  2.2305   |
|  1 | -1.5106 |  0.039807 |
|  2 |  1.2697 | -1.27     |

PCA captures linear variation. The two-dimensional view loses residual differences in ordering habits.

## Abnormal baskets

| method                 |   flags |   TP |   precision |   recall |      F1 |
|:-----------------------|--------:|-----:|------------:|---------:|--------:|
| Absolute z > 3         |     120 |  120 |     1       |    1     | 1       |
| IQR                    |     156 |  120 |     0.76923 |    1     | 0.86957 |
| Isolation forest 0.005 |      60 |   60 |     1       |    0.5   | 0.66667 |
| Isolation forest 0.01  |     120 |  117 |     0.975   |    0.975 | 0.975   |
| Isolation forest 0.02  |     240 |  120 |     0.5     |    1     | 0.66667 |

Training value skewness is 10.58. Choose the highest-F1 rule on this benchmark (Absolute z > 3); validate it against genuinely reviewed cases before production. Many extremes can inflate the mean and SD and mask each other. Here the injections are rare and unusually far from normal orders.

## Held-out restaurant ratings

Panel sparsity 91.7942%; global-mean RMSE 1.17510, item-neighbour RMSE 1.00545. For each candidate, take up to 10 restaurants the user rated in training with positive cosine similarity to the candidate, highest similarity first. Ties go to the smaller restaurant ID. Similarity is computed on user-centred ratings. Add the similarity-weighted mean of the neighbours’ centred ratings to the user’s training mean. This pools taste information across the sparse panel. A user with no useful neighbours falls back to their training mean, or the global training mean for a new user. The final lists use all ratings and exclude every observed item.

|   user |   rank |   restaurant |   prediction |
|-------:|-------:|-------------:|-------------:|
|      1 |      1 |           71 |       2.4691 |
|      1 |      2 |           58 |       2.3439 |
|      1 |      3 |           56 |       2.2886 |
|      1 |      4 |           46 |       2.2824 |
|      1 |      5 |            6 |       2.2787 |
|      2 |      1 |           42 |       4.7815 |
|      2 |      2 |           68 |       4.7236 |
|      2 |      3 |           10 |       4.6988 |
|      2 |      4 |            8 |       4.6801 |
|      2 |      5 |           59 |       4.6446 |
|      3 |      1 |            1 |       4      |
|      3 |      2 |           11 |       4      |
|      3 |      3 |           12 |       4      |
|      3 |      4 |           13 |       4      |
|      3 |      5 |           14 |       4      |
