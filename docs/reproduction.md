# Reproduction run

Commands were executed sequentially from the repository root using the same interpreter.

## data/generate_data.py

```text
$ PYTHONPATH=. python data/generate_data.py
orders.csv rows: 12400 | unique order_id: 12000 | duplicates: 400
cancel rate (clean): 0.0653 | restaurants 240 | customers 1800
interactions: 19694 sparsity: 0.9179 | tickets 600 | docs 18 | golden 16
exit 0
```

## scripts/check_raw_data.py

```text
$ PYTHONPATH=. python scripts/check_raw_data.py
Raw orders: 12400 (expected 12400)
Unique order IDs: 12000 (expected 12000)
Exact duplicate rows: 400 (expected 400)
Anomaly truth rows: 120 (expected 120)
Distinct anomaly IDs present in orders: 120 (expected 120)
Tickets: 600 (expected 600)
Ticket categories: 6 (expected 6)
Policy documents: 18 (expected 18)
Distinct policy IDs: 18 (expected 18)
Golden questions: 16 (expected 16)
Golden questions with a matching policy: 16 (expected 16)
exit 0
```

## scripts/partA_clean_and_audit.py

```text
$ PYTHONPATH=. python scripts/partA_clean_and_audit.py
Maximum absolute NumPy–pandas differences: late percentage 3.55e-15, mean ETA 2.84e-14
11960 clean orders; train 9568, test 2392; join and NumPy assertions passed
exit 0
```

## scripts/partB_eta.py

```text
$ PYTHONPATH=. python scripts/partB_eta.py
62 configurations; selected Lasso; test RMSE 5.576 vs 14.750
exit 0
```

## scripts/calibrate_eta.py

```text
$ PYTHONPATH=. python scripts/calibrate_eta.py
Overall coverage was 2,143 of 2,392 test orders (89.6%).
exit 0
```

## scripts/partB_cancel.py

```text
$ PYTHONPATH=. python scripts/partB_cancel.py
XGBoost; threshold 0.56; test AP 0.3440; INR 5023.0/1000
exit 0
```

## scripts/partB_neural.py

```text
$ PYTHONPATH=. python scripts/partB_neural.py
MLP: 4545 parameters; best epoch 4; test AP 0.2871; reload passed
exit 0
```

## scripts/partC_customer_intelligence.py

```text
$ PYTHONPATH=. python scripts/partC_customer_intelligence.py
Three customer segments; item-based RMSE 1.0055, baseline 1.1751
exit 0
```

## scripts/partD_build_index.py

```text
$ PYTHONPATH=. python scripts/partD_build_index.py
Indexed 18 policy documents in Chroma (384-D, cosine).
Refund-only example: [('ZPOL-RF-01', 0.584406316280365), ('ZPOL-RF-02', 0.48514896631240845), ('ZPOL-RF-03', 0.3628441095352173)]
exit 0
```

## scripts/partD_evaluate.py

```text
$ PYTHONPATH=. python scripts/partD_evaluate.py
reranked MRR 0.8620; threshold 0.25; combined behaviour 0.8750
exit 0
```

## scripts/partE_responsible_ai.py

```text
$ PYTHONPATH=. python scripts/partE_responsible_ai.py
5 cities; selection ratio 0.826; shifted distance PSI 4.895
exit 0
```

## scripts/partE_verify.py

```text
$ PYTHONPATH=. python scripts/partE_verify.py
API parity and 422 passed; release gates passed and negative control exited 1; Uvicorn healthy; 200 requests, p95 22.357 ms
exit 0
```
