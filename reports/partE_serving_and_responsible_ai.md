# Serving and responsible AI

## Deployment contract

Serve the saved ETA and cancellation pipelines from one FastAPI process. Shared feature construction includes the training restaurant frequencies. See docs/verification_log.md for API parity, negative controls and measured HTTP latency.

## Unshifted input drift

| feature         | role                |   bins |          KS |         p |        PSI | status   |
|:----------------|:--------------------|-------:|------------:|----------:|-----------:|:---------|
| items           | model input         |      6 |   0.0080477 |   0.99962 | 0.00074379 | no drift |
| order_value_inr | model input         |     10 |   0.013273  |   0.88611 | 0.0016765  | no drift |
| distance_km     | model input         |     10 |   0.014177  |   0.84707 | 0.0030852  | no drift |
| prep_time_min   | not a model feature |     10 |   0.014361  |   0.83238 | 0.0029713  | no drift |
| rider_load      | model input         |      5 |   0.0047687 |   1       | 0.000899   | no drift |
| promo_used      | model input         |      1 |   0.0080477 |   0.99962 | 0          | no drift |
| weather         | model input         |      4 | nan         | nan       | 0.0006817  | no drift |

## Stress test

| feature         | role                |   bins |          KS |             p |        PSI | status            |
|:----------------|:--------------------|-------:|------------:|--------------:|-----------:|:------------------|
| items           | model input         |      6 |   0.0080477 |   0.99962     | 0.00074379 | no drift          |
| order_value_inr | model input         |     10 |   0.013273  |   0.88611     | 0.0016765  | no drift          |
| distance_km     | model input         |     10 |   0.61784   |   3.4091e-321 | 4.8945     | significant drift |
| prep_time_min   | not a model feature |     10 |   0.014361  |   0.83238     | 0.0029713  | no drift          |
| rider_load      | model input         |      5 |   0.0047687 |   1           | 0.000899   | no drift          |
| promo_used      | model input         |      1 |   0.0080477 |   0.99962     | 0          | no drift          |
| weather         | model input         |      4 | nan         | nan           | 0.23256    | significant drift |

Distance increased by 4 km; heavy rain rises to 598 orders out of 2392. Quantile edges use training data, duplicate edges collapse, missing weather has its own category. Investigate sustained significant PSI against business changes and logging defects. Retrain only after labelled data confirm performance deterioration and the challenger passes release gates.

## City fairness

| city      |   orders |   positives |   selection |     TPR |     FPR |   precision |
|:----------|---------:|------------:|------------:|--------:|--------:|------------:|
| Bengaluru |      518 |          33 |     0.2027  | 0.63636 | 0.1732  |     0.2     |
| Delhi     |      450 |          25 |     0.17778 | 0.64    | 0.15059 |     0.2     |
| Hyderabad |      426 |          29 |     0.18779 | 0.68966 | 0.15113 |     0.25    |
| Mumbai    |      525 |          29 |     0.21524 | 0.68966 | 0.1875  |     0.17699 |
| Pune      |      473 |          41 |     0.19873 | 0.63415 | 0.15741 |     0.2766  |

Demographic parity difference 0.0375, equal-opportunity difference 0.0555, min/max selection ratio 0.8260 (above 0.80). Per-city positive counts are small. Pool several future weeks before acting on rate gaps. Human review can catch false alarms but consumes support capacity.

## Human oversight

| score_band      | action                         |   orders_per_1000 |   modeled_cost_INR_per_1000 |
|:----------------|:-------------------------------|------------------:|----------------------------:|
| p < 0.56        | No action                      |           802.68  |                     2709    |
| 0.56 ≤ p < 0.75 | Proactive confirmation message |           141.72  |                     1812.3  |
| p ≥ 0.75        | Human support call             |            55.602 |                      501.67 |

The lower boundary minimises training OOF cost. The upper boundary maximises precision among higher sweep thresholds retaining ≥25% recall when available. Costs use the brief’s INR 120 missed-event and INR 15 false-contact assumptions; separate message and call labour costs are unknown. No band triggers an automatic cancellation.

## Privacy and retention

| File              | Column/key          | Classification    | Reason                                                             |
|:------------------|:--------------------|:------------------|:-------------------------------------------------------------------|
| orders.csv        | order_id            | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| orders.csv        | customer_id         | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| orders.csv        | restaurant_id       | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| orders.csv        | order_ts            | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| orders.csv        | city                | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| orders.csv        | items               | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| orders.csv        | order_value_inr     | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| orders.csv        | distance_km         | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| orders.csv        | prep_time_min       | Non-identifying   | Operational feature or outcome in isolation.                       |
| orders.csv        | rider_load          | Non-identifying   | Operational feature or outcome in isolation.                       |
| orders.csv        | weather             | Non-identifying   | Operational feature or outcome in isolation.                       |
| orders.csv        | payment_mode        | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| orders.csv        | promo_used          | Non-identifying   | Operational feature or outcome in isolation.                       |
| orders.csv        | delivery_time_min   | Non-identifying   | Operational feature or outcome in isolation.                       |
| orders.csv        | cancelled           | Non-identifying   | Operational feature or outcome in isolation.                       |
| orders.csv        | refund_issued       | Non-identifying   | Operational feature or outcome in isolation.                       |
| customers.csv     | customer_id         | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| customers.csv     | city                | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| customers.csv     | monthly_orders      | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| customers.csv     | avg_order_value_inr | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| customers.csv     | promo_share         | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| customers.csv     | late_night_share    | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| restaurants.csv   | restaurant_id       | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| restaurants.csv   | cuisine             | Non-identifying   | Operational feature or outcome in isolation.                       |
| restaurants.csv   | rating              | Non-identifying   | Operational feature or outcome in isolation.                       |
| restaurants.csv   | avg_prep_min        | Non-identifying   | Operational feature or outcome in isolation.                       |
| restaurants.csv   | price_tier          | Non-identifying   | Operational feature or outcome in isolation.                       |
| anomaly_truth.csv | order_id            | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| interactions.csv  | user_id             | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| interactions.csv  | restaurant_id       | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| interactions.csv  | rating              | Non-identifying   | Operational feature or outcome in isolation.                       |
| tickets.csv       | ticket_id           | Direct identifier | Stable key identifies a record or entity in this synthetic system. |
| tickets.csv       | text                | Quasi-identifier  | Location, timing, text or behaviour may enable linkage.            |
| tickets.csv       | category            | Non-identifying   | Operational feature or outcome in isolation.                       |
| help_center.json  | doc_id              | Non-identifying   | Public fictional policy reference or authored benchmark text.      |
| help_center.json  | text                | Non-identifying   | Public fictional policy reference or authored benchmark text.      |
| golden_set.json   | question            | Non-identifying   | Public fictional policy reference or authored benchmark text.      |
| golden_set.json   | expected_doc_id     | Non-identifying   | Public fictional policy reference or authored benchmark text.      |

Prediction logs omit identifiers and request bodies because operational metrics can be aggregated without customer linkage. Pseudonymisation replaces an identifier with a reversible or linkable token. Anonymisation prevents reasonable re-identification, including via combinations of indirect identifiers. Exact scores and timestamps still merit access controls and short retention.

## Release criteria

The 5% minimum minority share is configurable because genuine rare events can fall below a fixed general-purpose threshold. Monitor recall, false alarms and cost as prevalence changes.
