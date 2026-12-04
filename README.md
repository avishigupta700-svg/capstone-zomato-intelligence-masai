# Zomato Order Intelligence

A reproducible, CPU-based capstone on fictional food-delivery data. At checkout the API estimates delivery time and flags orders for proactive confirmation. The support endpoint retrieves fictional policies, cites its source and applies input, similarity and output checks. All model training and evaluation use the included generator supplied by the course.

## Results from the assessment data

| Task | Held-out result |
|---|---|
| ETA regression | Lasso RMSE 5.576 minutes versus 14.750 for the training-mean baseline. Mean absolute error is 4.15 minutes. |
| Cancellation risk | XGBoost average precision 0.3440. The training cost sweep selects 0.56. Modelled intervention cost is INR 5,023 per 1,000 test orders. |
| Neural challenger | PyTorch MLP average precision 0.2871. The saved model reproduces the best validation logits. |
| Item-based recommendation | Held-out rating RMSE 1.0055 versus 1.1751 for the global mean. |
| Support retrieval | Cross-encoder reranking achieves hit rate at three of 0.875 and MRR of 0.862 on 16 supplied questions. This small set is used for retriever selection. |
| Serving | Five complete test orders match offline predictions. Malformed orders return 422. A refused injection and a service health probe are recorded in docs/verification_log.md. |

## Setup

The reference implementation uses Linux, Python 3.12, CPU PyTorch and the exact library versions in requirements.txt. Run every command from the repository root. Linux users can install the CPU wheel first and then resolve the remaining packages from their usual package index.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install 'torch==2.9.1+cpu' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
export PYTHONPATH=.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
```

On Apple Silicon use Python 3.12 and omit the Linux-specific PyTorch installation command. The platform-specific lines in requirements.txt select native PyTorch and XGBoost on macOS. Native XGBoost may require the Homebrew libomp runtime. Linux is the tested environment. On Intel Macs use a compatible Linux x86-64 environment for the pinned stack.

## Run the service with the supplied fitted models

```bash
python scripts/partD_build_index.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the interactive API documentation at the local server's `/docs` path. Try `GET /health`, then submit the following JSON to `POST /predict/eta` or `POST /predict/cancel-risk`.

```json
{"restaurant_id":12,"order_ts":"2026-04-08T20:30:00","city":"Delhi","items":3,"order_value_inr":710,"distance_km":4.8,"rider_load":2,"weather":"rain","payment_mode":"upi","promo_used":0}
```

For `POST /support/ask`, use `{"question":"What does ZPOL-GC-04 say?"}`. The policy response includes source IDs and guard decisions. `GET /info` shows the model names, feature names and versions. Keep the checked-in restaurant lookup alongside the joblib files. Only load models from a trusted source.

## Reproduce all five parts

```bash
PYTHONPATH=. python scripts/reproduce.py
```

The runner invokes the stages below in order, stops at the first failure and records their observed outputs in docs/reproduction.md. It rebuilds generated data, reports and artefacts. For individual stages, prefix the path with `PYTHONPATH=. python`.

| Stage command path | Reference output or check |
|---|---|
| data/generate_data.py | 12,400 orders, 400 duplicates, clean cancellation rate 0.0653, 19,694 ratings |
| scripts/check_raw_data.py | Generator structure matches all checks |
| scripts/partA_clean_and_audit.py | 11,960 cleaned orders, 9,568 train and 2,392 test |
| scripts/partB_eta.py | 62 configurations, selected Lasso |
| scripts/partB_cancel.py | Selected XGBoost and threshold 0.56 |
| scripts/partB_neural.py | 4,545 parameters and reloaded-weight check |
| scripts/partC_customer_intelligence.py | Three segments and held-out rating RMSE 1.0055 |
| scripts/partD_build_index.py | 18 policies indexed, refund-only query demonstrated |
| scripts/partD_evaluate.py | Four retrievers, 100 triage tickets, eight out-of-scope questions, guard and judge evaluations |
| scripts/partE_responsible_ai.py | Five-city fairness audit, two drift scenarios and model cards |
| scripts/partE_verify.py | API parity, passing gates, intentionally failing gates, 200 requests and live Uvicorn health check |

Check only the API with `PYTHONPATH=. python tests/api_checks.py`. Run the release gates with `PYTHONPATH=. python mlops/pipeline_gates.py`. Add `--simulate-failure` for a controlled nonzero exit. Make this check part of release review.

## Support backends and review

Sentence embeddings use all-MiniLM-L6-v2. The reranker uses ms-marco-MiniLM-L-6-v2. The first retrieval run needs the model weights; subsequent runs can use the local cache. The reference run used local model directories. To reuse an offline copy, set ZOMATO_MODEL_DIR to the parent of directories named all-MiniLM-L6-v2 and ms-marco-MiniLM-L-6-v2. Rebuild the 384-dimensional cosine Chroma collection with the index script after a fresh clone. The index directory is excluded from Git.

The reference run used the brief's permitted deterministic fallback for language generation after the instruction-model weight download timed out. Ticket triage uses keyword rules, grounded answers copy the top policy, the second input check uses a heuristic, and the judge scores overlap. These constraints matter: near-perfect triage on templated tickets does not establish performance on new customer complaints. A quoted policy can still be the wrong answer. The report records these failures.

For the student evaluation, inspect the eight responses in experiments/answers_for_review.csv. Enter an independent integer accuracy score (1–5) per ID into experiments/human_accuracy.csv with columns id,accuracy. Re-run scripts/partD_evaluate.py to produce the judge-agreement comparison. Review analytical interpretations in your own words before submitting.

## Containers

```bash
docker build -t zomato-intelligence .
docker run --rm -p 8000:8000 zomato-intelligence
```

The image serves the checked-in predictive models. Build the index inside the container or provide the persisted index and matching local model cache to enable policy retrieval. Without an index, support returns the documented refusal. The reference verification log records the local Uvicorn alternative because Docker was unavailable.

## Project map

| Path | Contents |
|---|---|
| data/ | Original generator, its eight outputs, four Part A splits and the out-of-scope questions |
| src/ | Cleaning, feature engineering, neural network, recommender, metrics and report formatting |
| scripts/ | Reproduction entry point and runnable Parts A–E |
| reports/ | Seven reports, including one per predictive modelling stage |
| experiments/ | ETA experiment log, full cancellation cost sweep and answer-review material |
| models/ | Saved ETA and cancellation pipelines, neural weights, thresholds and metadata |
| app/, guardrails/, prompts/ | API, retrieval, ticket classification, answer generation and guard logic |
| mlops/, tests/ | Drift measures, monitoring, release gates and service contract checks |
| docs/ | Reproduction and verification logs, model cards, decision records and risk register |
| logs/, chroma_store/ | Local runtime outputs excluded from Git |

## Raw data dictionary

| orders.csv field | Meaning |
|---|---|
| order_id | Synthetic order key |
| customer_id | Foreign key into customers.csv |
| restaurant_id | Foreign key into restaurants.csv |
| order_ts | Timestamp, initially year-first or day-first |
| city | Delivery city with spelling, case and spacing variants |
| items | Number of basket items |
| order_value_inr | Basket value in INR, sometimes formatted with currency prefix and commas |
| distance_km | Restaurant-to-customer distance in kilometres |
| prep_time_min | Realised kitchen preparation time, excluded at checkout |
| rider_load | Orders already assigned to the rider, assumed observable at checkout |
| weather | Clear, rain or heavy rain; the literal NA represents missing weather |
| payment_mode | UPI, card, cash on delivery or wallet |
| promo_used | Promotion applied, 0 or 1 |
| delivery_time_min | Realised delivery duration in minutes; regression target |
| cancelled | Cancellation indicator; classification target |
| refund_issued | Post-outcome refund indicator used only in the leakage demonstration |

| Other generator output | Columns or keys and meaning |
|---|---|
| restaurants.csv | restaurant_id identifies the restaurant, cuisine is its food category, rating is its score, avg_prep_min is historical preparation duration, price_tier is 1–3 |
| customers.csv | customer_id and city identify the synthetic customer record and city; monthly_orders, avg_order_value_inr, promo_share and late_night_share describe order behaviour |
| interactions.csv | user_id identifies a member of a separate ratings panel, restaurant_id identifies an item, rating is 1–5. Panel user IDs and customer IDs are separate namespaces |
| anomaly_truth.csv | order_id identifies an injected extreme basket. Only Part C scoring reads these labels to evaluate detectors |
| tickets.csv | ticket_id identifies a ticket, text is its complaint and category its labelled route |
| help_center.json | doc_id is a fictional policy reference and text its full content |
| golden_set.json | question is a benchmark request and expected_doc_id its correct policy |

All scripts use seed 42 for stochastic analysis. The course generator retains seed 2026 and its prescribed internal seeds. Reported costs, fairness comparisons and policy text describe this fictional dataset.

