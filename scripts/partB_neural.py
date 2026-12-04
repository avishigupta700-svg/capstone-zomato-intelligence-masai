import joblib
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import average_precision_score as ap
from sklearn.model_selection import train_test_split
from src.features import splits
from src.neural import CancellationMLP
from src.report import read_json, table, write_report
from src.risk import operating_point, sweep

torch.manual_seed(42)
torch.set_num_threads(1)
train, test = splits()
saved = joblib.load("models/cancel_pipeline.joblib")


def transform(df):
    features = saved["build_features"].transform(df)
    return torch.tensor(saved["preprocess"].transform(features), dtype=torch.float32)


x = transform(train)
y = torch.tensor(train.cancelled.to_numpy(), dtype=torch.float32)
a, b = train_test_split(
    np.arange(len(train)), test_size=0.2, stratify=train.cancelled, random_state=42
)
model = CancellationMLP(x.shape[1])
formula = (x.shape[1] + 1) * 64 + (64 + 1) * 32 + 33 + 2 * (64 + 32)
assert formula == sum(p.numel() for p in model.parameters())
loss_fn = nn.BCEWithLogitsLoss(pos_weight=(1 - y[a]).sum() / y[a].sum())
opt = torch.optim.Adam(model.parameters(), lr=0.002)
schedule = torch.optim.lr_scheduler.ReduceLROnPlateau(
    opt, mode="max", factor=0.5, patience=3
)
batches = DataLoader(TensorDataset(x[a], y[a]), batch_size=256, shuffle=True)
best = -1.0
history = []
for epoch in range(1, 61):
    model.train()
    total = 0.0
    for xb, yb in batches:
        opt.zero_grad()
        loss = loss_fn(model(xb), yb)
        loss.backward()
        opt.step()
        total += loss.item() * len(xb)
    model.eval()
    with torch.no_grad():
        logits = model(x[b])
        score = ap(y[b], logits.sigmoid().numpy())
    history.append(
        dict(
            epoch=epoch,
            loss=total / len(a),
            validation_AP=score,
            lr=opt.param_groups[0]["lr"],
        )
    )
    schedule.step(score)
    if score > best:
        best = score
        best_epoch = epoch
        best_logits = logits.clone()
        torch.save(model.state_dict(), "models/cancel_mlp.pt")
    if epoch - best_epoch >= 8:
        break
restored = CancellationMLP(x.shape[1])
restored.load_state_dict(torch.load("models/cancel_mlp.pt", weights_only=True))
restored.eval()
with torch.no_grad():
    logits = restored(x[b])
    assert torch.allclose(logits, best_logits, atol=1e-6, rtol=0)
    grid = sweep(y[b].numpy(), logits.sigmoid().numpy())
    neural_t = grid.loc[grid.cost_per_1000.idxmin(), "threshold"]
    neural_probs = restored(transform(test)).sigmoid().numpy()
policy = read_json("models/cancel_threshold.json")
rows = []
for name, prob, t in [
    (policy["model"], saved.predict_proba(test)[:, 1], policy["threshold"]),
    ("MLP", neural_probs, neural_t),
]:
    rows.append(
        dict(
            model=name,
            AP=ap(test.cancelled, prob),
            **operating_point(test.cancelled, prob, t),
        )
    )
bestcost = min(rows, key=lambda row: row["cost_per_1000"])
sections = [
    (
        "Design",
        f"{x.shape[1]} inputs → 64 → 32 → 1 logit. Batch normalisation before ReLU in each hidden layer. Parameter formula (inputs+1)×64 + 65×32 + 33 + 2×(64+32) = {formula}, verified by enumeration. Weighted BCE and Adam fit mini-batches of 256. Shared frozen Stage 2 preprocessing uses full training-set statistics. The validation split is stratified.",
    ),
    (
        "Learning curve",
        table(history)
        + f"\n\nBest epoch {best_epoch}, AP {best:.4f}. Reloaded weights reproduce its validation logits within 1e-6.",
    ),
    (
        "Decision",
        table(rows)
        + f"\n\n{bestcost['model']} has the lower measured test cost. The MLP threshold minimises validation cost, while Stage 2 uses out-of-fold cost. Keep the Stage 2 pipeline as the operational baseline: it has explicit preprocessing and simpler operational review. Compare both on future time periods before changing a customer-facing decision.",
    ),
]
write_report("reports/partB_neural_challenger.md", "Neural challenger", sections)
print(
    f"MLP: {formula} parameters; best epoch {best_epoch}; test AP {rows[1]['AP']:.4f}; reload passed"
)
