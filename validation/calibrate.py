"""Pure agreement statistics for indicator validation. No I/O, no bd_gis imports."""
import math

import numpy as np


class InsufficientData(ValueError):
    pass


class ZeroVariance(ValueError):
    pass


def _check(x, y):
    if len(x) != len(y):
        raise ValueError("x and y must be the same length")
    if len(x) < 3:
        raise InsufficientData(f"need at least 3 pairs, got {len(x)}")
    if any(isinstance(v, bool) for v in x) or any(isinstance(v, bool) for v in y):
        raise ValueError("boolean values are not valid numeric inputs")
    ax, ay = np.asarray(x, float), np.asarray(y, float)
    if not (np.all(np.isfinite(ax)) and np.all(np.isfinite(ay))):
        raise ValueError("non-finite (NaN or Inf) values in x or y")
    return ax, ay


def _average_ranks(arr):
    """Compute average ranks (1-based) handling ties identically to scipy.stats.rankdata."""
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(len(arr), dtype=float)
    sorted_vals = arr[order]
    i = 0
    n = len(arr)
    while i < n:
        j = i
        while j + 1 < n and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i:j + 1]] = avg_rank
        i = j + 1
    return ranks


def pearson_r(x, y):
    ax, ay = _check(x, y)
    # numpy std defaults to population (ddof=0); the value cancels in the corrcoef ratio
    if ax.std() == 0 or ay.std() == 0:
        raise ZeroVariance("zero variance in x or y")
    r = float(np.corrcoef(ax, ay)[0, 1])
    return float(np.clip(r, -1.0, 1.0))


def spearman_r(x, y):
    """Spearman rank correlation (average-rank tie handling)."""
    ax, ay = _check(x, y)
    rx, ry = _average_ranks(ax), _average_ranks(ay)
    if rx.std() == 0 or ry.std() == 0:
        raise ZeroVariance("zero variance in ranked x or y")
    r = float(np.corrcoef(rx, ry)[0, 1])
    return float(np.clip(r, -1.0, 1.0))


def pearson_ci_95(r, n):
    """Two-sided 95% Fisher-z confidence interval (lo, hi) for Pearson r.

    Requires n >= 4 (Fisher-z standard error is 1 / sqrt(n - 3)).
    At n = 7 (Bangladesh GAUL divisions), even r = 0.50 spans [-0.40, +0.91],
    demonstrating why division-level validation cannot separate tiers reliably.
    """
    if isinstance(r, bool) or not isinstance(r, (int, float)) or not math.isfinite(r) or not (-1.0 <= r <= 1.0):
        raise ValueError(f"r must be finite in [-1, 1], got {r!r}")
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"n must be an integer, got {n!r}")
    if n < 4:
        raise InsufficientData(f"Fisher-z CI requires n >= 4, got {n}")
    if abs(r) >= 1.0:
        return (float(r), float(r))
    z = math.atanh(r)
    se = 1.0 / math.sqrt(n - 3)
    margin = 1.959963984540054 * se
    return (math.tanh(z - margin), math.tanh(z + margin))


def r_squared(x, y):
    """Coefficient of determination (Nash-Sutcliffe efficiency) 1 - SS_res / SS_tot."""
    ax, ay = _check(x, y)
    ss_tot = float(np.sum((ay - ay.mean()) ** 2))
    if ss_tot == 0.0:
        raise ZeroVariance("zero variance in reference y")
    ss_res = float(np.sum((ax - ay) ** 2))
    return 1.0 - ss_res / ss_tot


def mae(x, y):
    ax, ay = _check(x, y)
    return float(np.mean(np.abs(ax - ay)))


def rmse(x, y):
    ax, ay = _check(x, y)
    d = ax - ay
    return float(np.sqrt(np.mean(d * d)))


def bias(x, y):
    """Mean signed error, mean(predicted - reference)."""
    ax, ay = _check(x, y)
    return float(np.mean(ax - ay))


def continuous_stats(pairs):
    """pairs: list of (predicted, reference). Returns dict of stats."""
    pred = [p for p, _ in pairs]
    ref = [r for _, r in pairs]
    return {
        "pearson_r": pearson_r(pred, ref),
        "mae": mae(pred, ref),
        "rmse": rmse(pred, ref),
        "bias": bias(pred, ref),
        "n": len(pairs),
    }


def _check_labels(pred_labels, ref_labels):
    """Validate label sequences for categorical agreement metrics."""
    if len(pred_labels) != len(ref_labels):
        raise ValueError("label lists must be the same length")
    if len(pred_labels) < 3:
        raise InsufficientData(f"need at least 3 samples, got {len(pred_labels)}")
    for seq_name, seq in (("pred_labels", pred_labels), ("ref_labels", ref_labels)):
        for lab in seq:
            if lab is None:
                raise ValueError(f"None label in {seq_name}")
            if isinstance(lab, float) and not math.isfinite(lab):
                raise ValueError(f"non-finite label {lab!r} in {seq_name}")


def cohens_kappa(pred_labels, ref_labels):
    """Cohen's kappa chance-adjusted categorical agreement statistic."""
    _check_labels(pred_labels, ref_labels)
    n = len(pred_labels)
    labels = sorted(set(ref_labels) | set(pred_labels))
    po = sum(1 for p, r in zip(pred_labels, ref_labels) if p == r) / n
    pe = sum(
        (sum(1 for p in pred_labels if p == lab) / n)
        * (sum(1 for r in ref_labels if r == lab) / n)
        for lab in labels
    )
    if pe >= 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1.0 - pe)


def categorical_stats(pred_labels, ref_labels):
    """Overall accuracy and per-class user/producer accuracy."""
    _check_labels(pred_labels, ref_labels)
    n = len(pred_labels)
    correct = sum(1 for p, r in zip(pred_labels, ref_labels) if p == r)
    labels = sorted(set(ref_labels) | set(pred_labels))
    per_class = {}
    for lab in labels:
        tp = sum(1 for p, r in zip(pred_labels, ref_labels) if p == lab and r == lab)
        pred_lab = sum(1 for p in pred_labels if p == lab)
        ref_lab = sum(1 for r in ref_labels if r == lab)
        per_class[lab] = {
            "user_acc": (tp / pred_lab) if pred_lab else 0.0,
            "producer_acc": (tp / ref_lab) if ref_lab else 0.0,
        }
    return {"overall_accuracy": correct / n, "n": n, "per_class": per_class}
