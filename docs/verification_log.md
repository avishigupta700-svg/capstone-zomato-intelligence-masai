# Executable verification log

## API checks

```text
$ python tests/api_checks.py
5 API/offline rows: max ETA, risk differences = [0.0, 0.0]
Root, health, info and valid POSTs passed; invalid items 422; injection refused; policy response: {'answer': 'Gift cards are valid for 12 months from the date of purchase and cannot be exchanged for cash.', 'refused': False, 'sources': ['ZPOL-GC-04'], 'guardrails': {'input': 'allow', 'keyword': False, 'security_classifier': False, 'retriever': 'offline policy lookup', 'output': 'scrubbed'}}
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

Docker executable unavailable in this run. The permitted local Uvicorn alternative was exercised. Uvicorn listened on loopback port 41049. GET /health returned {"status": "ok"}. The Dockerfile can be built with `docker build -t zomato-intelligence .` and run with `docker run --rm -p 8000:8000 zomato-intelligence`. The service uses the bundled policy lookup when semantic retrieval assets are unavailable.

## Latency on 200 alternating prediction requests

| Requests | Errors | P50 ms | P95 ms | P99 ms | Last 100 risk flags |
|---:|---:|---:|---:|---:|---:|
| 200 | 0 | 13.043 | 19.360 | 22.976 | 14.0% |

Middleware latency includes request validation and prediction. P99 captures slow outliers customers experience even when mean latency is low. The ETA confidence field uses the validation fraction within ten minutes. Classification confidence uses the model score assigned to the selected action and is uncalibrated.

## Twenty prediction logs

```jsonl
{"timestamp": "2026-12-05T06:53:33.521397+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 30.94965137197314, "confidence": 0.9420062695924765, "latency_ms": 11.08271, "error": false}
{"timestamp": "2026-12-05T06:53:33.533213+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.4431588053703308, "confidence": 0.5568411946296692, "latency_ms": 10.81769, "error": false}
{"timestamp": "2026-12-05T06:53:33.545107+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 83.64925078634576, "confidence": 0.9420062695924765, "latency_ms": 10.91976, "error": false}
{"timestamp": "2026-12-05T06:53:33.557950+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.27788132429122925, "confidence": 0.7221186757087708, "latency_ms": 11.80414, "error": false}
{"timestamp": "2026-12-05T06:53:33.570869+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 43.10738955050985, "confidence": 0.9420062695924765, "latency_ms": 11.70265, "error": false}
{"timestamp": "2026-12-05T06:53:33.583574+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.3755056858062744, "confidence": 0.6244943141937256, "latency_ms": 11.43018, "error": false}
{"timestamp": "2026-12-05T06:53:33.597854+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 55.3529524323223, "confidence": 0.9420062695924765, "latency_ms": 13.04774, "error": false}
{"timestamp": "2026-12-05T06:53:33.611910+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.5127102732658386, "confidence": 0.4872897267341614, "latency_ms": 12.6491, "error": false}
{"timestamp": "2026-12-05T06:53:33.624802+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 91.02383139992139, "confidence": 0.9420062695924765, "latency_ms": 11.56003, "error": false}
{"timestamp": "2026-12-05T06:53:33.637728+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.49294137954711914, "confidence": 0.5070586204528809, "latency_ms": 11.81167, "error": false}
{"timestamp": "2026-12-05T06:53:33.656513+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 39.448754432635155, "confidence": 0.9420062695924765, "latency_ms": 17.636, "error": false}
{"timestamp": "2026-12-05T06:53:33.673618+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.4286133646965027, "confidence": 0.5713866353034973, "latency_ms": 15.73317, "error": false}
{"timestamp": "2026-12-05T06:53:33.687057+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 42.57356261096352, "confidence": 0.9420062695924765, "latency_ms": 12.345, "error": false}
{"timestamp": "2026-12-05T06:53:33.700052+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.23501712083816528, "confidence": 0.7649828791618347, "latency_ms": 12.04327, "error": false}
{"timestamp": "2026-12-05T06:53:33.713291+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 43.493996168316265, "confidence": 0.9420062695924765, "latency_ms": 12.19977, "error": false}
{"timestamp": "2026-12-05T06:53:33.725943+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.23248440027236938, "confidence": 0.7675155997276306, "latency_ms": 11.55248, "error": false}
{"timestamp": "2026-12-05T06:53:33.738209+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 59.15086979651145, "confidence": 0.9420062695924765, "latency_ms": 11.22819, "error": false}
{"timestamp": "2026-12-05T06:53:33.750109+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.31389620900154114, "confidence": 0.6861037909984589, "latency_ms": 11.03553, "error": false}
{"timestamp": "2026-12-05T06:53:33.763795+00:00", "model_version": "8457a79aa252", "endpoint": "/predict/eta", "prediction": 37.005983293315325, "confidence": 0.9420062695924765, "latency_ms": 12.68369, "error": false}
{"timestamp": "2026-12-05T06:53:33.779296+00:00", "model_version": "445ba1604a1f", "endpoint": "/predict/cancel-risk", "prediction": 0.42524808645248413, "confidence": 0.5747519135475159, "latency_ms": 13.98818, "error": false}
```
