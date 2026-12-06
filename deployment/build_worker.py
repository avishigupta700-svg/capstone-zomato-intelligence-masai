"""Export one self-contained Worker module from the versioned Python models and UI.

Usage from repository root: PYTHONPATH=. python deployment/build_worker.py OUTPUT.mjs
"""
import json
from pathlib import Path
import sys
import joblib
import pandas as pd
import numpy as np
from app.main import app
from app.workspace import order_rows, reports, panel, threshold_scenarios
from app.policy_lookup import TOPICS, policies
from app.support import RULES
from guardrails.input_guard import KEYWORDS, LEVEL2, REFUSAL
from src.features import CATEGORICAL, NUMERIC
from src.report import read_json,digest

def transform(pipe):
    prep=pipe["preprocess"]
    num, cat=prep.named_transformers_["num"],prep.named_transformers_["cat"]
    return dict(medians=num[0].statistics_.tolist(),means=num[1].mean_.tolist(),
                scales=num[1].scale_.tolist(),modes=cat[0].statistics_.tolist(),
                categories=[a.tolist() for a in cat[1].categories_],drop=cat[1].drop=="first")

def small_tree(t):
    if "leaf" in t:
        return t["leaf"]
    children={c["nodeid"]:c for c in t["children"]}
    return [int(t["split"][1:]),float(np.float32(t["split_condition"])),
            small_tree(children[t["yes"]]),small_tree(children[t["no"]])]

def build(path):
    pipelines={k:joblib.load(f"models/{k}_pipeline.joblib") for k in ["eta","cancel"]}
    eta,risk=pipelines.values()
    reg=eta["model"]
    booster=risk["model"].get_booster()
    base=float(json.loads(booster.save_config())["learner"]["learner_model_param"]["base_score"].strip("[]"))
    cf,rests=panel()
    ratings=pd.read_csv("data/interactions.csv").sort_values("restaurant_id")
    models={k:dict(model=type(m["model"]).__name__,version=digest(f"models/{k}_pipeline.joblib")[:12],
                     features=m["preprocess"].get_feature_names_out().tolist()) for k,m in pipelines.items()}
    web=Path("app/web")
    assets={"/ui/"+p.relative_to(web).as_posix():p.read_text() for p in web.rglob("*") if p.is_file()}
    assets.update({"/":assets["/ui/index.html"],"/dashboard":assets["/ui/index.html"]})
    rows = order_rows(eta, risk)
    calibration = read_json("models/eta_intervals.json")
    assert calibration["model_version"] == models["eta"]["version"]
    threshold = read_json("models/cancel_threshold.json")["threshold"]
    data=dict(intervals=calibration, scenarios=threshold_scenarios(rows, threshold),assets=assets,eta=transform(eta),cancel=transform(risk),num=NUMERIC,cat=CATEGORICAL,
              restaurants=rests.to_dict(orient="index"),freq=eta["build_features"].kw_args["freq_counts"],
              beta=reg.coef_.tolist(),intercept=float(reg.intercept_),margin=float(np.log(base/(1-base))),
              trees=[small_tree(json.loads(t)) for t in booster.get_dump(dump_format="json")],
              threshold=read_json("models/cancel_threshold.json")["threshold"],models=models,
              orders=rows,reports=reports(),policies=policies(),topics=TOPICS,
              keywords=KEYWORDS,level2=LEVEL2,refusal=REFUSAL,triage=RULES,
              panel={int(u):g[["restaurant_id","rating"]].values.tolist() for u,g in ratings.groupby("user_id")},
              sims=cf.similarity.tolist(),schema=app.openapi())
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("const DATA="+json.dumps(data,separators=(",",":"),allow_nan=False)+";\n"+Path("deployment/worker.mjs").read_text())
if __name__=="__main__":
    build(Path(sys.argv[1]))
