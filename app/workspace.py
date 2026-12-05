"""Read-only workspace data, loaded from the same version as the predictions."""
from functools import lru_cache
import json
from pathlib import Path
import pandas as pd
from fastapi import APIRouter, HTTPException, Request
from src.recommender import ItemRecommender
from app.support import classify_ticket

router=APIRouter()
REPORTS={p.stem:p for p in sorted(Path("reports").glob("part*.md"))}

def order_rows(eta,cancel):
    rows=pd.read_csv("data/test.csv").sort_values("order_ts",ascending=False)
    rows["eta"]=eta.predict(rows)
    rows["risk"]=cancel.predict_proba(rows)[:,1]
    columns=["order_id","city","order_ts","distance_km","order_value_inr","items","weather","delivery_time_min","eta","risk","cancelled"]
    return json.loads(rows[columns].to_json(orient="values",double_precision=10))

@router.get("/api/orders")
def orders(request:Request):
    return request.app.state.order_rows

@router.get("/api/reports")
def reports():
    return {key:path.read_text() for key,path in REPORTS.items()}

@lru_cache(maxsize=1)
def panel():
    model=ItemRecommender().fit(pd.read_csv("data/interactions.csv"))
    restaurants=pd.read_csv("data/restaurants.csv").set_index("restaurant_id")
    return model,restaurants

@router.get("/api/recommendations/{user_id}")
def recommendations(user_id:int):
    model,restaurants=panel()
    if user_id not in model.means:
        raise HTTPException(404,"No ratings for this panel user.")
    return {"user_id":user_id,"recommendations":[
        {"restaurant_id":i,"cuisine":restaurants.at[i,"cuisine"],"predicted_rating":round(s,6)}
        for i,s in model.recommend(user_id)]}

def route_ticket(text):
    label=classify_ticket(text,Path("prompts/triage_zero_shot.txt").read_text())
    return {"category":"needs_review" if label=="INVALID" else label}
