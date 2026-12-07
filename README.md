# Zomato Order Intelligence

Maintained by Avishi.

A reproducible, CPU-based capstone on fictional food-delivery data. At checkout the API estimates delivery time and flags orders for proactive confirmation. The support endpoint retrieves fictional policies, cites its source and applies input, similarity and output checks. All model training and evaluation use the included generator supplied by the course.

## Open the complete application

The frontend and FastAPI backend run together. Extract the repository, open Terminal in the folder containing this README, and use Python 3.12. On Linux or Apple Silicon macOS, run the following commands.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-runtime.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open **127.0.0.1:8000/dashboard** in your browser. Stop the service with Ctrl+C. On Windows PowerShell, use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` for the first two commands. On Intel Macs, the pinned Linux x86-64 Docker path avoids native-wheel compatibility problems. Run from the repository root so the service can find the versioned data and models.

| Workspace screen | What you can do |
|---|---|
| Overview | Filter 2,392 held-out orders by city, month, risk and ID. Open an order to compare predictions with the recorded outcome. |
| Delivery ETA | Run the fitted Lasso model and see a distance-specific delivery range with a 90% coverage target. |
| Cancellation risk | Use the same order inputs to score it with XGBoost. The saved 0.56 threshold determines the contact flag. Move the simulator slider to compare the workload and cost of other thresholds on 2,392 held-out orders. |
| Support assistant | Ask a policy question and inspect its source, or classify a support ticket. The initial install includes an offline policy lookup. |
| Customer intelligence | Get five unseen restaurants for a ratings-panel user and inspect segment and anomaly results. |
| Evaluation & safety | Read the seven measured reports and inspect successful API calls from this browser session. |

The web UI calls relative paths on its own server. Opening an HTML file directly from Finder cannot start the backend. `GET /health` checks service startup, `/docs` provides the Python API console, and `/openapi.json` contains its schema.

## Deploy from GitHub, step by step

1. Extract the entire ZIP, including the hidden Git directory. Open a terminal in the extracted `zomato-intelligence` folder. Run `git status` and `git log --oneline` to confirm that the project history is present.
2. In GitHub, create an empty repository named `zomato-intelligence`. Leave the README, license and gitignore options unchecked. Choose the visibility required by your course.
3. Copy the new repository's HTTPS URL. In the extracted project, replace the example URL below with yours and run both commands.

   ```bash
   git remote add origin https://github.com/YOUR-USERNAME/zomato-intelligence.git
   git push -u origin main
   ```

4. In Render, choose **New → Web Service**, connect your GitHub repository and select the **main** branch. Choose the **Python 3** runtime. The web service will serve both the dashboard and the FastAPI endpoints. GitHub Pages provides static hosting.
5. Set the build command to `python -m pip install -r requirements-runtime.txt` and the start command to `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`. In the service environment set `PYTHON_VERSION` to `3.12.12`, `OPENBLAS_NUM_THREADS` to `1` and `OMP_NUM_THREADS` to `1`. Set the health check path to `/health`, leave the root directory blank and deploy.
6. Open the service URL followed by `/dashboard`. Choose **Delivery ETA → Run prediction**. The bundled example should return **67.8 min**. The same order in **Cancellation risk** should return **27.1%**. Open `/docs` to inspect and try the Python API. Subsequent deploys can use the same repository and branch.

Provider instructions: [Push an existing repository](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) · [Deploy FastAPI on Render](https://render.com/docs/deploy-fastapi).

## Dashboard checks and interpretation

**Cancellation scenarios.** The range control runs from 0% to 100%. The scenario table compares each choice with the deployed 56% rule, using ₹15 per false alarm and ₹120 per missed cancellation. Costs are modelled on labelled orders. The comparison measures neither real contact costs nor cancellations prevented.

**ETA ranges.** Run `PYTHONPATH=. python scripts/calibrate_eta.py` after rebuilding the ETA model. Calibration uses five-fold out-of-fold predictions on 9,568 training orders. The ranges covered 2,143 of 2,392 test deliveries (89.6%) and 80 of 91 deliveries with missing distances (87.9%). Band-level results appear in the ETA report.

**Support.** The support evaluation now scores final answers separately for offline and semantic serving. The semantic route checks the top dense cosine similarity before any policy answer, including explicit policy IDs and recognised intents. The support report includes nine targeted regression cases and eight out-of-scope questions. The human evaluation covers eight answers and is summarised below.

**Continuous integration.** The Dashboard checks workflow runs the API checks, dashboard checks, Python/Worker parity tests and a real Chromium interaction on pull requests and pushes to main. The served dashboard files are in `app/web/`.

## Private web deployment

The portable Worker backend scores new orders using the fitted coefficients, training preprocessors, restaurant lookup and XGBoost trees exported from the Python pipelines. The Worker uses deterministic policy lookup and rule-based triage. Its reports and order explorer use the versioned test-set snapshot. Restaurant recommendations use training-derived similarities refitted on the complete ratings panel. No customer accounts or write access are required for this read-only capstone demo.

Rebuild the self-contained deployment module with `PYTHONPATH=. python deployment/build_worker.py build/index.mjs`. The exporter requires the full environment. For regression checks use `PYTHONPATH=. python tests/workspace_checks.py` and `PYTHONPATH=. python tests/worker_parity.py`. The latter requires Node.js and compares 2,393 model inputs including unseen restaurants and missing values.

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
| scripts/calibrate_eta.py | Training-only interval calibration, 89.6% coverage on 2,392 test orders |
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

Avishi rated the eight answers in [the review set](experiments/answers_for_review.csv). Her [accuracy ratings](experiments/human_accuracy.csv) averaged 4.75/5. The automated evaluator gave all eight answers 5/5. They agreed exactly on seven answers (87.5%), with a mean absolute difference of 0.25 points. The disagreement was question 2, about refund timing after cancellation. Re-run `scripts/partD_evaluate.py` to reproduce the [comparison](reports/partD_support_assistant.md#human-evaluation).

## Containers

```bash
docker build -t zomato-intelligence .
docker run --rm -p 8000:8000 zomato-intelligence
```

The image serves the checked-in predictive models. Build the index inside the container or provide the persisted index and matching local model cache to enable semantic policy retrieval. Without a usable semantic index and locally cached model weights, support uses the bundled policy lookup. Ambiguous or unsupported requests receive a refusal. Restart the service after installing the semantic index and local weights. The reference verification log records the local Uvicorn alternative because Docker was unavailable.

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

