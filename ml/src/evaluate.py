"""Class-aware evaluation: per-class precision/recall/F1, macro-F1, confusion matrix.

Accuracy is reported only alongside the per-class metrics, never alone.

CLI (re-evaluates the saved model on its held-out sessions):
    python -m ml.src.evaluate
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = REPO_ROOT / "ml" / "reports"


def compute_metrics(y_true, y_pred, classes) -> dict:
    classes = list(classes)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=classes)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = np.divide(cm, row_sums, out=np.zeros_like(cm, dtype=float), where=row_sums > 0)
    return {
        "classes": classes,
        "per_class": {c: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4),
                          "f1": round(float(f[i]), 4), "support": int(s[i])}
                      for i, c in enumerate(classes)},
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=classes, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, labels=classes, average="weighted", zero_division=0)), 4),
        "accuracy": round(float(np.mean(np.asarray(y_true) == np.asarray(y_pred))), 4),
        "confusion_matrix": {"labels": classes, "rows_are": "reference_label", "cols_are": "prediction",
                             "counts": cm.tolist(), "row_normalised": np.round(cm_norm, 4).tolist()},
    }


def summarise_folds(fold_metrics: list[dict]) -> dict:
    classes = fold_metrics[0]["classes"]
    def ms(vals):
        return {"mean": round(float(np.mean(vals)), 4), "std": round(float(np.std(vals)), 4)}
    return {
        "n_folds": len(fold_metrics),
        "macro_f1": ms([m["macro_f1"] for m in fold_metrics]),
        "per_class_f1": {c: ms([m["per_class"][c]["f1"] for m in fold_metrics]) for c in classes},
        "per_class_recall": {c: ms([m["per_class"][c]["recall"] for m in fold_metrics]) for c in classes},
    }


def metrics_markdown(m: dict, title: str) -> str:
    lines = [f"### {title}", "", "| Class | Precision | Recall | F1 | Support (windows) |", "|---|---:|---:|---:|---:|"]
    for c, v in m["per_class"].items():
        lines.append(f"| {c} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['support']} |")
    lines += ["", f"**Macro-F1:** {m['macro_f1']:.3f} · weighted-F1: {m['weighted_f1']:.3f} · "
              f"accuracy: {m['accuracy']:.3f} (accuracy shown for completeness only)", "",
              "Confusion matrix (rows = reference label, columns = model prediction, counts):", "",
              "| reference \\ predicted | " + " | ".join(m["classes"]) + " |",
              "|---|" + "---:|" * len(m["classes"])]
    for c, row in zip(m["classes"], m["confusion_matrix"]["counts"]):
        lines.append(f"| {c} | " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(lines) + "\n"


def cv_markdown(summary: dict, title: str) -> str:
    lines = [f"### {title}", "", f"Session-grouped {summary['n_folds']}-fold CV, mean ± std across folds.", "",
             "| Class | F1 | Recall |", "|---|---:|---:|"]
    for c in summary["per_class_f1"]:
        f, r = summary["per_class_f1"][c], summary["per_class_recall"][c]
        lines.append(f"| {c} | {f['mean']:.3f} ± {f['std']:.3f} | {r['mean']:.3f} ± {r['std']:.3f} |")
    mf = summary["macro_f1"]
    lines += ["", f"**Macro-F1:** {mf['mean']:.3f} ± {mf['std']:.3f}"]
    return "\n".join(lines) + "\n"


def main() -> None:
    from ml.src import features, inference, preprocessing

    model, meta = inference.load_model()
    windows, signals = preprocessing.load_or_build_windows()
    test = windows["session_id"].isin(meta["test_sessions"]).to_numpy()
    X = features.extract_feature_matrix(signals[test], meta["channel_set"])
    y_pred = model.predict(X)
    m = compute_metrics(windows.loc[test, "reference_label"], y_pred, preprocessing.CLASSES)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "holdout_reeval.json").write_text(json.dumps(m, indent=2))
    print(metrics_markdown(m, f"Re-evaluation of {meta['model_version']} on held-out sessions"))


if __name__ == "__main__":
    main()
