# Executable verification log

## API checks

```text
$ python tests/api_checks.py
5 API/offline rows: max ETA, risk differences = [0.0, 0.0]
Root, health, info and valid POSTs passed; invalid items 422; injection refused; policy response: {'answer': 'Gift cards are valid for 12 months from the date of purchase and cannot be exchanged for cash.', 'refused': False, 'sources': ['ZPOL-GC-04'], 'guardrails': {'input': 'allow', 'keyword': False, 'security_classifier': False, 'similarity': 'passed', 'output': 'scrubbed', 'dense_cosine': 0.4371095895767212}}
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

Docker executable unavailable in this run. The permitted local Uvicorn alternative was exercised. Uvicorn listened on loopback port 51843. GET /health returned {"status": "ok"}. The Dockerfile can be built with `docker build -t zomato-intelligence .` and run with `docker run --rm -p 8000:8000 zomato-intelligence`. A container without the rebuilt Chroma store refuses policy questions.

## Latency on 200 alternating prediction requests

| Requests | Errors | P50 ms | P95 ms | P99 ms | Last 100 risk flags |
|---:|---:|---:|---:|---:|---:|
| 200 | 0 | 14.051 | 19.662 | 26.637 | 14.0% |

Middleware latency includes request validation and prediction. P99 captures slow outliers customers experience even when mean latency is low. The ETA confidence field uses the validation fraction within ten minutes. Classification confidence uses the model score assigned to the selected action and is uncalibrated.

## Twenty prediction logs

```jsonl
{"timestamp": "2026-12-04T04:50:18.287958+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 30.94965137197314, "confidence": 0.9420062695924765, "latency_ms": 13.16637, "error": false}
{"timestamp": "2026-12-04T04:50:18.302206+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.4431588053703308, "confidence": 0.5568411946296692, "latency_ms": 13.18831, "error": false}
{"timestamp": "2026-12-04T04:50:18.320933+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 83.64925078634576, "confidence": 0.9420062695924765, "latency_ms": 17.50796, "error": false}
{"timestamp": "2026-12-04T04:50:18.337124+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.27788132429122925, "confidence": 0.7221186757087708, "latency_ms": 14.86308, "error": false}
{"timestamp": "2026-12-04T04:50:18.362762+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 43.10738955050985, "confidence": 0.9420062695924765, "latency_ms": 24.21556, "error": false}
{"timestamp": "2026-12-04T04:50:18.389859+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.3755056858062744, "confidence": 0.6244943141937256, "latency_ms": 23.35746, "error": false}
{"timestamp": "2026-12-04T04:50:18.406272+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 55.3529524323223, "confidence": 0.9420062695924765, "latency_ms": 15.22392, "error": false}
{"timestamp": "2026-12-04T04:50:18.426117+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.5127102732658386, "confidence": 0.4872897267341614, "latency_ms": 18.75433, "error": false}
{"timestamp": "2026-12-04T04:50:18.445568+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 91.02383139992139, "confidence": 0.9420062695924765, "latency_ms": 17.51194, "error": false}
{"timestamp": "2026-12-04T04:50:18.460648+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.49294137954711914, "confidence": 0.5070586204528809, "latency_ms": 12.95281, "error": false}
{"timestamp": "2026-12-04T04:50:18.476821+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 39.448754432635155, "confidence": 0.9420062695924765, "latency_ms": 14.38088, "error": false}
{"timestamp": "2026-12-04T04:50:18.493995+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.4286133646965027, "confidence": 0.5713866353034973, "latency_ms": 15.91693, "error": false}
{"timestamp": "2026-12-04T04:50:18.509825+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 42.57356261096352, "confidence": 0.9420062695924765, "latency_ms": 14.34929, "error": false}
{"timestamp": "2026-12-04T04:50:18.525342+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.23501712083816528, "confidence": 0.7649828791618347, "latency_ms": 14.22646, "error": false}
{"timestamp": "2026-12-04T04:50:18.538894+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 43.493996168316265, "confidence": 0.9420062695924765, "latency_ms": 12.50533, "error": false}
{"timestamp": "2026-12-04T04:50:18.552458+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.23248440027236938, "confidence": 0.7675155997276306, "latency_ms": 12.49899, "error": false}
{"timestamp": "2026-12-04T04:50:18.572551+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 59.15086979651145, "confidence": 0.9420062695924765, "latency_ms": 17.76683, "error": false}
{"timestamp": "2026-12-04T04:50:18.587887+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.31389620900154114, "confidence": 0.6861037909984589, "latency_ms": 14.03844, "error": false}
{"timestamp": "2026-12-04T04:50:18.603753+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 37.005983293315325, "confidence": 0.9420062695924765, "latency_ms": 14.21112, "error": false}
{"timestamp": "2026-12-04T04:50:18.620210+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.42524808645248413, "confidence": 0.5747519135475159, "latency_ms": 15.1946, "error": false}
```
