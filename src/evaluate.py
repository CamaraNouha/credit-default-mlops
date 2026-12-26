"""Métriques d'évaluation et mesures d'inférence."""

import time
import tracemalloc

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_metrics(y_true, proba, threshold: float = 0.5) -> dict:
    """Métriques de classification à partir des probabilités de défaut."""
    y_pred = (np.asarray(proba) >= threshold).astype(int)
    auc = roc_auc_score(y_true, proba)
    return {
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro")), 4),
        "roc_auc": round(float(auc), 4),
        "gini": round(float(2 * auc - 1), 4),
        "precision_defaut": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall_defaut": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
    }


def confusion(y_true, proba, threshold: float = 0.5) -> dict:
    """Matrice de confusion sous forme lisible."""
    y_pred = (np.asarray(proba) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {"vrais_negatifs": int(tn), "faux_positifs": int(fp),
            "faux_negatifs": int(fn), "vrais_positifs": int(tp)}


def measure_inference(model, X_sample, n_repeats: int = 200) -> dict:
    """Latence d'une prédiction unitaire et mémoire pour un lot."""
    one_row = X_sample.iloc[[0]]
    model.predict_proba(one_row)  # échauffement

    timings = []
    for _ in range(n_repeats):
        start = time.perf_counter()
        model.predict_proba(one_row)
        timings.append((time.perf_counter() - start) * 1000)

    tracemalloc.start()
    model.predict_proba(X_sample)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "latence_ms_p50": round(float(np.percentile(timings, 50)), 3),
        "latence_ms_p95": round(float(np.percentile(timings, 95)), 3),
        "taille_lot": len(X_sample),
        "memoire_pic_lot_mb": round(peak / 1e6, 3),
    }