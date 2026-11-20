from __future__ import annotations

import numpy as np


def corr(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    valid = np.isfinite(a) & np.isfinite(b)
    if valid.sum() < 20 or np.std(a[valid]) < 1.0e-12 or np.std(b[valid]) < 1.0e-12:
        return np.nan
    return float(np.corrcoef(a[valid], b[valid])[0, 1])


def _nearest_centroid_balanced_accuracy(features, labels, seed=2026, max_points=120_000):
    features = np.asarray(features, dtype=float)
    labels = np.asarray(labels, dtype=int)
    valid = np.all(np.isfinite(features), axis=1) & (labels >= 0)
    features, labels = features[valid], labels[valid]
    rng = np.random.default_rng(seed)
    if len(labels) > max_points:
        idx = rng.choice(len(labels), max_points, replace=False)
        features, labels = features[idx], labels[idx]
    order = rng.permutation(len(labels))
    split = max(1, len(order) // 2)
    train, test = order[:split], order[split:]
    mean = np.mean(features[train], axis=0)
    scale = np.std(features[train], axis=0)
    scale[scale < 1.0e-9] = 1.0
    ztrain = (features[train] - mean) / scale
    ztest = (features[test] - mean) / scale
    classes = np.unique(labels[train])
    centroids = np.stack([np.mean(ztrain[labels[train] == c], axis=0) for c in classes])
    distance = np.sum((ztest[:, None, :] - centroids[None, :, :]) ** 2, axis=-1)
    predicted = classes[np.argmin(distance, axis=1)]
    recalls = []
    for cls in classes:
        mask = labels[test] == cls
        if mask.sum() >= 20:
            recalls.append(np.mean(predicted[mask] == cls))
    return float(np.mean(recalls)) if recalls else np.nan


def _crossplot_connectivity(x, y, bins=36):
    """Return occupied-component diagnostics for the central 98% crossplot support."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = x[valid], y[valid]
    if len(x) < 500:
        return {"components": 0, "largest_fraction": np.nan, "occupied_bins": 0}
    xlo, xhi = np.quantile(x, [0.01, 0.99])
    ylo, yhi = np.quantile(y, [0.01, 0.99])
    keep = (x >= xlo) & (x <= xhi) & (y >= ylo) & (y <= yhi)
    hist, _, _ = np.histogram2d(x[keep], y[keep], bins=bins, range=((xlo, xhi), (ylo, yhi)))
    occupied = hist >= max(2, int(0.00002 * keep.sum()))
    seen = np.zeros_like(occupied, dtype=bool)
    sizes = []
    for i in range(bins):
        for j in range(bins):
            if not occupied[i, j] or seen[i, j]:
                continue
            stack = [(i, j)]
            seen[i, j] = True
            size = 0
            while stack:
                ci, cj = stack.pop()
                size += 1
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        if di == 0 and dj == 0:
                            continue
                        ni, nj = ci + di, cj + dj
                        if 0 <= ni < bins and 0 <= nj < bins and occupied[ni, nj] and not seen[ni, nj]:
                            seen[ni, nj] = True
                            stack.append((ni, nj))
            sizes.append(size)
    occupied_count = int(occupied.sum())
    largest = max(sizes) / occupied_count if occupied_count else np.nan
    return {"components": len(sizes), "largest_fraction": float(largest), "occupied_bins": occupied_count}


def cross_property_metrics(phi, vp, vs, rho, facies, confidence=None, entropy=None):
    phi = np.asarray(phi)
    vp = np.asarray(vp)
    vs = np.asarray(vs)
    rho = np.asarray(rho)
    facies = np.asarray(facies, dtype=int)
    metrics = {
        "corr_phi_vp_global": corr(phi, vp),
        "corr_phi_vs_global": corr(phi, vs),
        "corr_phi_rho_global": corr(phi, rho),
        "corr_vp_vs_global": corr(vp, vs),
        "corr_vp_rho_global": corr(vp, rho),
        "corr_vs_rho_global": corr(vs, rho),
    }
    per_facies = {"phi_vp": [], "phi_vs": [], "phi_rho": []}
    facies_counts = {}
    for cls in np.unique(facies[facies >= 0]):
        mask = facies == cls
        facies_counts[str(int(cls))] = int(mask.sum())
        if mask.sum() >= 200:
            per_facies["phi_vp"].append(corr(phi[mask], vp[mask]))
            per_facies["phi_vs"].append(corr(phi[mask], vs[mask]))
            per_facies["phi_rho"].append(corr(phi[mask], rho[mask]))
    metrics["facies_sample_counts"] = facies_counts
    for name, values in per_facies.items():
        metrics[f"median_within_facies_corr_{name}"] = float(np.nanmedian(values)) if values else np.nan
        metrics[f"max_within_facies_corr_{name}"] = float(np.nanmax(values)) if values else np.nan
    features = np.column_stack((phi, vp, vs, rho))
    metrics["nearest_centroid_facies_balanced_accuracy"] = _nearest_centroid_balanced_accuracy(features, facies)
    if confidence is not None:
        confidence = np.asarray(confidence, dtype=float)
        metrics["median_facies_confidence"] = float(np.nanmedian(confidence))
        metrics["facies_transition_fraction_conf_lt_0_75"] = float(np.nanmean(confidence < 0.75))
    if entropy is not None:
        metrics["median_facies_entropy"] = float(np.nanmedian(np.asarray(entropy, dtype=float)))
    for name, x, y in (("phi_vp", phi, vp), ("phi_vs", phi, vs), ("phi_rho", phi, rho)):
        connected = _crossplot_connectivity(x, y)
        metrics[f"{name}_occupied_components"] = connected["components"]
        metrics[f"{name}_largest_component_fraction"] = connected["largest_fraction"]
        metrics[f"{name}_occupied_bins"] = connected["occupied_bins"]
    return metrics


def add_cross_property_gates(metrics, gate):
    # Global trends: all four primary curves must participate in the validation.
    gate("global_phi_vp_trend", metrics["corr_phi_vp_global"] < -0.30, metrics["corr_phi_vp_global"])
    gate("global_phi_vs_trend", metrics["corr_phi_vs_global"] < -0.25, metrics["corr_phi_vs_global"])
    gate("global_phi_rho_trend", metrics["corr_phi_rho_global"] < -0.45, metrics["corr_phi_rho_global"])
    gate("global_vp_vs_coherence", metrics["corr_vp_vs_global"] > 0.35, metrics["corr_vp_vs_global"])
    gate("global_vp_rho_coherence", metrics["corr_vp_rho_global"] > 0.20, metrics["corr_vp_rho_global"])
    gate("global_vs_rho_coherence", metrics["corr_vs_rho_global"] > 0.10, metrics["corr_vs_rho_global"])
    # Conditional trends must also hold in the least favourable represented facies.
    gate("within_facies_phi_vp", metrics["max_within_facies_corr_phi_vp"] < -0.10, metrics["max_within_facies_corr_phi_vp"])
    # Vs can have a weak local porosity trend in an individual carbonate facies
    # because pore shape and frame variability are explicit.  Require the
    # median facies trend to remain negative and reject only a clearly positive
    # least-favourable facies, instead of forcing every facies onto one line.
    gate("within_facies_phi_vs_median", metrics["median_within_facies_corr_phi_vs"] < -0.20, metrics["median_within_facies_corr_phi_vs"])
    gate("within_facies_phi_vs_no_positive_reversal", metrics["max_within_facies_corr_phi_vs"] < 0.15, metrics["max_within_facies_corr_phi_vs"])
    gate("within_facies_phi_rho", metrics["max_within_facies_corr_phi_rho"] < -0.10, metrics["max_within_facies_corr_phi_rho"])
    # The four curves must not encode almost perfectly isolated facies islands.
    gate("facies_not_nearly_deterministic", metrics["nearest_centroid_facies_balanced_accuracy"] < 0.92, metrics["nearest_centroid_facies_balanced_accuracy"])
    gate("soft_facies_transition_support", metrics.get("facies_transition_fraction_conf_lt_0_75", 0.0) > 0.10, metrics.get("facies_transition_fraction_conf_lt_0_75"))
    gate("facies_entropy_nonzero", metrics.get("median_facies_entropy", 0.0) > 0.15, metrics.get("median_facies_entropy"))
    for name in ("phi_vp", "phi_vs", "phi_rho"):
        value = metrics[f"{name}_largest_component_fraction"]
        gate(f"{name}_connected_support", value > 0.82, value)
