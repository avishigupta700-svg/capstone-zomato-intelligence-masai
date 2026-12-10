# Executable verification log

## API checks

```text
$ python tests/api_checks.py
5 API/offline rows: max ETA, risk differences = [0.0, 0.0]
Missing semantic assets refused the explicit gift-card policy question.
Root, health, info and valid POSTs passed; invalid items 422; injection refused; policy response: {'answer': 'Gift cards are valid for 12 months from the date of purchase and cannot be exchanged for cash.', 'refused': False, 'sources': ['ZPOL-GC-04'], 'guardrails': {'input': 'allow', 'keyword': False, 'security_classifier': False, 'similarity': 'passed', 'output': 'scrubbed', 'dense_cosine': 0.4371095895767212, 'selection': 'matched policy intent'}}
exit 0
```

## Passing release gates

```text
$ python mlops/pipeline_gates.py
PASS data: finite after imputation
PASS data: expected feature width
PASS data: binary target
PASS data: no constant features
PASS data: minority share
PASS model: ETA RMSE 30% below baseline
PASS model: finite probabilities
PASS model: average precision twice prevalence
PASS output: positive ETA
PASS output: binary cancel decisions
exit 0
```

## Deliberately failing release gate

```text
$ python mlops/pipeline_gates.py --simulate-failure
PASS data: finite after imputation
PASS data: expected feature width
PASS data: binary target
FAIL data: no constant features
PASS data: minority share
PASS model: ETA RMSE 30% below baseline
PASS model: finite probabilities
PASS model: average precision twice prevalence
PASS output: positive ETA
PASS output: binary cancel decisions
exit 1
```

## Service startup

Docker executable unavailable in this run. The permitted local Uvicorn alternative was exercised. Uvicorn listened on loopback port 47809. GET /health returned {"status": "ok"}. The Dockerfile can be built with `docker build -t zomato-intelligence .` and run with `docker run --rm -p 8000:8000 zomato-intelligence`. The assessed endpoint refuses policy questions when semantic retrieval assets are unavailable. The optional keyword demo uses /support/demo.

## Latency on 200 alternating prediction requests

| Requests | Errors | P50 ms | P95 ms | P99 ms | Last 100 risk flags |
|---:|---:|---:|---:|---:|---:|
| 200 | 0 | 15.716 | 22.357 | 33.533 | 14.0% |

Middleware latency includes request validation and prediction. P99 captures slow outliers customers experience even when mean latency is low. The ETA confidence field uses the validation fraction within ten minutes. Classification confidence uses the model score assigned to the selected action and is uncalibrated.

## Twenty prediction logs

```jsonl
{"timestamp": "2026-12-10T08:39:19.910282+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 30.94965137197314, "confidence": 0.9420062695924765, "latency_ms": 14.17466, "error": false}
{"timestamp": "2026-12-10T08:39:19.926628+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.4431588053703308, "confidence": 0.5568411946296692, "latency_ms": 15.13766, "error": false}
{"timestamp": "2026-12-10T08:39:19.942617+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 83.64925078634576, "confidence": 0.9420062695924765, "latency_ms": 14.85579, "error": false}
{"timestamp": "2026-12-10T08:39:19.957596+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.27788132429122925, "confidence": 0.7221186757087708, "latency_ms": 13.75575, "error": false}
{"timestamp": "2026-12-10T08:39:19.972218+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 43.10738955050985, "confidence": 0.9420062695924765, "latency_ms": 13.01866, "error": false}
{"timestamp": "2026-12-10T08:39:19.989043+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.3755056858062744, "confidence": 0.6244943141937256, "latency_ms": 15.15652, "error": false}
{"timestamp": "2026-12-10T08:39:20.004860+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 55.3529524323223, "confidence": 0.9420062695924765, "latency_ms": 14.66465, "error": false}
{"timestamp": "2026-12-10T08:39:20.021172+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.5127102732658386, "confidence": 0.4872897267341614, "latency_ms": 15.14733, "error": false}
{"timestamp": "2026-12-10T08:39:20.042563+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 91.02383139992139, "confidence": 0.9420062695924765, "latency_ms": 19.62003, "error": false}
{"timestamp": "2026-12-10T08:39:20.060058+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.49294137954711914, "confidence": 0.5070586204528809, "latency_ms": 15.96551, "error": false}
{"timestamp": "2026-12-10T08:39:20.076586+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 39.448754432635155, "confidence": 0.9420062695924765, "latency_ms": 15.10821, "error": false}
{"timestamp": "2026-12-10T08:39:20.093201+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.4286133646965027, "confidence": 0.5713866353034973, "latency_ms": 14.73628, "error": false}
{"timestamp": "2026-12-10T08:39:20.109841+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 42.57356261096352, "confidence": 0.9420062695924765, "latency_ms": 15.24276, "error": false}
{"timestamp": "2026-12-10T08:39:20.128986+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.23501712083816528, "confidence": 0.7649828791618347, "latency_ms": 17.35276, "error": false}
{"timestamp": "2026-12-10T08:39:20.147221+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 43.493996168316265, "confidence": 0.9420062695924765, "latency_ms": 16.63525, "error": false}
{"timestamp": "2026-12-10T08:39:20.164206+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.23248440027236938, "confidence": 0.7675155997276306, "latency_ms": 14.90225, "error": false}
{"timestamp": "2026-12-10T08:39:20.179854+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 59.15086979651145, "confidence": 0.9420062695924765, "latency_ms": 14.45226, "error": false}
{"timestamp": "2026-12-10T08:39:20.196278+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.31389620900154114, "confidence": 0.6861037909984589, "latency_ms": 15.0533, "error": false}
{"timestamp": "2026-12-10T08:39:20.212880+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 37.005983293315325, "confidence": 0.9420062695924765, "latency_ms": 15.3237, "error": false}
{"timestamp": "2026-12-10T08:39:20.228269+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.42524808645248413, "confidence": 0.5747519135475159, "latency_ms": 13.98962, "error": false}
```
