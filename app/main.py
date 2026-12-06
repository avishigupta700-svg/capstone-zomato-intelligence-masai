from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import Literal
import joblib
import pandas as pd
from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app import workspace
from app.policy_lookup import lookup
from app.support_assets import semantic_available
from app.support import answer
from mlops.monitoring import Monitor
from src.eta_interval import interval
from src.features import INPUTS
from src.report import read_json, digest


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    restaurant_id: int = Field(ge=1)
    order_ts: datetime
    city: Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune"]
    items: int = Field(ge=1)
    order_value_inr: float = Field(gt=0)
    distance_km: float | None = Field(default=None, gt=0)
    rider_load: int | None = Field(default=None, ge=0)
    weather: Literal["clear", "rain", "heavy_rain"]
    payment_mode: Literal["upi", "card", "cod", "wallet"]
    promo_used: Literal[0, 1]

    def frame(self):
        return pd.DataFrame([self.model_dump(mode="json")])[INPUTS].apply(
            lambda s: (
                pd.to_numeric(s, errors="raise")
                if s.name in ["distance_km", "rider_load"]
                else s
            )
        )


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=2000)


@asynccontextmanager
async def lifespan(app):
    state = app.state
    state.eta = joblib.load("models/eta_pipeline.joblib")
    state.cancel = joblib.load("models/cancel_pipeline.joblib")
    state.policy = read_json("models/cancel_threshold.json")
    state.eta_info = read_json("models/eta_meta.json")
    state.versions = {
        task: digest(path)[:12]
        for task, path in {
            "eta": "models/eta_pipeline.joblib",
            "cancel": "models/cancel_pipeline.joblib",
        }.items()
    }
    state.order_rows = workspace.order_rows(state.eta,state.cancel)
    state.scenarios = workspace.threshold_scenarios(state.order_rows, state.policy["threshold"])
    state.intervals = read_json("models/eta_intervals.json")
    if state.intervals["model_version"] != state.versions["eta"]:
        raise RuntimeError("Rebuild intervals with scripts/calibrate_eta.py for this model.")
    state.semantic_support = semantic_available()
    state.monitor = Monitor()
    yield


app = FastAPI(title="Zomato Order Intelligence", lifespan=lifespan)
app.include_router(workspace.router)
WEB = Path(__file__).with_name("web")
app.mount("/ui", StaticFiles(directory=WEB), name="workspace_assets")

@app.get("/dashboard", include_in_schema=False)
def dashboard():
    return FileResponse(WEB / "index.html")

ROUTES = {"/predict/eta": "eta", "/predict/cancel-risk": "cancel"}


@app.middleware("http")
async def log_predictions(request: Request, call_next):
    route = request.url.path
    if route not in ROUTES:
        return await call_next(request)
    start = perf_counter()
    error = True
    try:
        response = await call_next(request)
        error = response.status_code >= 400
        return response
    finally:
        prediction, confidence, flag = getattr(
            request.state, "metrics", (None, None, None)
        )
        app.state.monitor.record(
            route,
            app.state.versions[ROUTES[route]],
            prediction,
            confidence,
            (perf_counter() - start) * 1000,
            error,
            flag,
        )


@app.get("/")
def home(request: Request):
    if "text/html" in request.headers.get("accept",""):
        return dashboard()
    return {"message": "Zomato Order Intelligence — fictional capstone service"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/info")
def info():
    return {
        k: {
            "model": type(getattr(app.state, k)["model"]).__name__,
            "version": v,
            "inputs": INPUTS,
            "features": getattr(app.state, k)["preprocess"]
            .get_feature_names_out()
            .tolist(),
        }
        for k, v in app.state.versions.items()
    }


@app.post("/predict/eta")
def eta(order: Order, request: Request):
    value = float(app.state.eta.predict(order.frame())[0])
    request.state.metrics = (value, app.state.eta_info["validation_within_10min"], None)
    return {"eta_minutes": value, "interval": interval(value, order.distance_km, app.state.intervals), "model_version": app.state.versions["eta"]}


@app.post("/predict/cancel-risk")
def risk(order: Order, request: Request):
    p = float(app.state.cancel.predict_proba(order.frame())[0, 1])
    t = app.state.policy["threshold"]
    flag = bool(p >= t)
    request.state.metrics = (p, p if flag else 1 - p, flag)
    return {
        "cancel_probability": p,
        "flag": flag,
        "threshold": t,
        "model_version": app.state.versions["cancel"],
    }


@app.post("/support/ask")
def support(body: Question):
    if not app.state.semantic_support:
        return lookup(body.question)
    result = answer(body.question)
    if result["guardrails"].get("similarity") == "retrieval assets unavailable":
        return lookup(body.question)
    return result

@app.post("/support/triage")
def triage(body:Question):
    return workspace.route_ticket(body.question)
