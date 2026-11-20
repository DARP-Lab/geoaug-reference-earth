#!/usr/bin/env python3
"""Compare the v8 Buzios realization with QC-valid real DT-DTS-RHOB logs."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def parse_las(path: Path):
    lines = path.read_text(errors="ignore").splitlines()
    curves, in_curve, ascii_index = [], False, None
    for index, line in enumerate(lines):
        text = line.strip()
        lower = text.lower()
        if lower.startswith("~curve"):
            in_curve = True
            continue
        if lower.startswith("~ascii") or lower.startswith("~a "):
            ascii_index = index + 1
            break
        if in_curve:
            if lower.startswith("~"):
                in_curve = False
            elif text and not text.startswith("#"):
                curves.append(text.split(".", 1)[0].strip().split()[0].upper())
    if ascii_index is None or not curves:
        return curves, np.empty((0, len(curves)))
    rows = []
    for line in lines[ascii_index:]:
        text = line.strip()
        if not text or text.startswith(("#", "~")):
            continue
        values = np.fromstring(text.replace(",", " "), sep=" ")
        if len(values) == len(curves):
            rows.append(values)
    data = np.vstack(rows) if rows else np.empty((0, len(curves)))
    data[(data <= -900) | ~np.isfinite(data)] = np.nan
    return curves, data


def index_of(curves, candidates):
    for name in candidates:
        if name in curves:
            return curves.index(name)
    return None


def real_samples(las_dir: Path):
    pooled, per_well = [], []
    for path in sorted(las_dir.glob("*.las")):
        curves, data = parse_las(path)
        idt = index_of(curves, ("DT", "DTCO", "DTC", "AC"))
        idts = index_of(curves, ("DTS", "DTSM", "DTSH", "DTS1"))
        irho = index_of(curves, ("RHOB", "RHOZ", "DEN"))
        if None in (idt, idts, irho):
            continue
        rho = data[:, irho]
        vp = 304.8 / data[:, idt]
        vs = 304.8 / data[:, idts]
        valid = np.isfinite(rho) & np.isfinite(vp) & np.isfinite(vs)
        valid &= (1.7 < rho) & (rho < 3.2) & (1.5 < vp) & (vp < 8.0) & (0.5 < vs) & (vs < 5.0)
        if valid.sum() < 30:
            continue
        sample = np.column_stack((rho[valid], vp[valid], vs[valid]))
        pooled.append(sample)
        per_well.append({
            "well": path.stem,
            "n": int(len(sample)),
            "corr_rho_vp": float(np.corrcoef(sample[:, 0], sample[:, 1])[0, 1]),
            "corr_rho_vs": float(np.corrcoef(sample[:, 0], sample[:, 2])[0, 1]),
            "corr_vp_vs": float(np.corrcoef(sample[:, 1], sample[:, 2])[0, 1]),
        })
    if not pooled:
        raise RuntimeError(f"No simultaneous DT-DTS-RHOB samples found in {las_dir}")
    return np.vstack(pooled), per_well


def model_samples(model_root: Path, max_samples=300_000, seed=8026):
    mask = np.load(model_root / "geology/reservoir_mask.npy", mmap_mode="r").astype(bool)
    indices = np.flatnonzero(mask.ravel())
    rng = np.random.default_rng(seed)
    if len(indices) > max_samples:
        indices = rng.choice(indices, max_samples, replace=False)
    rho = np.load(model_root / "truth/rho_sat.npy", mmap_mode="r").ravel()[indices] / 1000.0
    vp = np.load(model_root / "truth/Vp.npy", mmap_mode="r").ravel()[indices] / 1000.0
    vs = np.load(model_root / "truth/Vs.npy", mmap_mode="r").ravel()[indices] / 1000.0
    return np.column_stack((rho, vp, vs))


def metrics(sample):
    q = lambda x: [float(v) for v in np.quantile(x, (0.01, 0.10, 0.50, 0.90, 0.99))]
    return {
        "n": int(len(sample)),
        "corr_rho_vp": float(np.corrcoef(sample[:, 0], sample[:, 1])[0, 1]),
        "corr_rho_vs": float(np.corrcoef(sample[:, 0], sample[:, 2])[0, 1]),
        "corr_vp_vs": float(np.corrcoef(sample[:, 1], sample[:, 2])[0, 1]),
        "rho_g_cm3_quantiles_01_10_50_90_99": q(sample[:, 0]),
        "vp_km_s_quantiles_01_10_50_90_99": q(sample[:, 1]),
        "vs_km_s_quantiles_01_10_50_90_99": q(sample[:, 2]),
    }


def make_figure(real, model, output):
    pairs = ((0, 1, r"Density (g/cm$^3$)", r"$V_P$ (km/s)", "rho-Vp"),
             (0, 2, r"Density (g/cm$^3$)", r"$V_S$ (km/s)", "rho-Vs"),
             (1, 2, r"$V_P$ (km/s)", r"$V_S$ (km/s)", "Vp-Vs"))
    fig, axes = plt.subplots(2, 3, figsize=(13.4, 7.6), constrained_layout=True)
    combined = np.vstack((real, model))
    limits = {}
    for ix, iy, _, _, name in pairs:
        xlo, xhi = np.quantile(combined[:, ix], (0.001, 0.999))
        ylo, yhi = np.quantile(combined[:, iy], (0.001, 0.999))
        xpad, ypad = 0.035*(xhi-xlo), 0.035*(yhi-ylo)
        limits[name] = (xlo-xpad, xhi+xpad, ylo-ypad, yhi+ypad)
    for row, (data, label, cmap) in enumerate(((real, "Real Buzios wells", "viridis"), (model, "GeoAug v8 full resolution", "magma"))):
        for col, (ix, iy, xlabel, ylabel, name) in enumerate(pairs):
            ax = axes[row, col]
            hb = ax.hexbin(data[:, ix], data[:, iy], gridsize=58, bins="log", mincnt=1, cmap=cmap)
            r = np.corrcoef(data[:, ix], data[:, iy])[0, 1]
            ax.set_title(f"{label}: {name}  |  r = {r:.3f}", fontsize=10)
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            xlo, xhi, ylo, yhi = limits[name]
            ax.set_xlim(xlo, xhi); ax.set_ylim(ylo, yhi)
            ax.grid(alpha=0.15)
            cb = fig.colorbar(hb, ax=ax, pad=0.01)
            cb.set_label("sample count per hexagon (log scale)", fontsize=8)
    fig.suptitle("Buzios calibration: real logs versus definitive GeoAug Benchmark v8", fontsize=15, weight="bold")
    fig.savefig(output, dpi=220)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--las-dir", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    real, per_well = real_samples(args.las_dir)
    model = model_samples(args.model_root)
    summary = {
        "method": "Pearson correlations after simultaneous DT-DTS-RHOB plausibility QC; model sampled reproducibly without replacement",
        "real_wells": metrics(real),
        "model_v8_full_resolution": metrics(model),
        "per_well": per_well,
    }
    (args.output_dir / "buzios_real_log_calibration.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (args.output_dir / "buzios_per_well_correlations.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=("well", "n", "corr_rho_vp", "corr_rho_vs", "corr_vp_vs"))
        writer.writeheader(); writer.writerows(per_well)
    make_figure(real, model, args.output_dir / "buzios_real_vs_v8_crossplots.png")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
