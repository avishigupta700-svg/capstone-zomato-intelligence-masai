import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score


def operating_point(y, probabilities, threshold):
    pred = probabilities >= threshold
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    p = tp / max(1, tp + fp)
    r = tp / max(1, tp + fn)
    f = 2 * p * r / (p + r) if p + r else 0.0
    assert np.allclose(
        [p, r, f],
        [
            precision_score(y, pred, zero_division=0),
            recall_score(y, pred, zero_division=0),
            f1_score(y, pred, zero_division=0),
        ],
    )
    return dict(
        threshold=float(threshold),
        TN=tn,
        FP=fp,
        FN=fn,
        TP=tp,
        precision=p,
        recall=r,
        F1=f,
        cost_per_1000=1000 * (120 * fn + 15 * fp) / len(y),
    )


def sweep(y, probabilities):
    return pd.DataFrame(
        [operating_point(y, probabilities, t / 100) for t in range(5, 96)]
    )
