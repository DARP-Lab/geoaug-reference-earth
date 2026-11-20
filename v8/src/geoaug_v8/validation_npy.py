from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .validation_core import add_cross_property_gates, corr, cross_property_metrics


def _load(root, path):
    return np.load(Path(root) / (path + ".npy"), mmap_mode="r", allow_pickle=False)


def _sample(root, n_traces, seed):
    mask = _load(root, "geology/reservoir_mask")
    nx, ny, _ = mask.shape
    rng = np.random.default_rng(seed)
    common = [
        "geology/facies", "geology/facies_confidence", "geology/facies_entropy",
        "pore_system/phi", "pore_system/pore_compliant", "pore_system/pore_reference", "pore_system/pore_stiff",
        "pore_system/aspect_ratio_compliant", "pore_system/aspect_ratio_reference", "pore_system/aspect_ratio_stiff",
        "fluids/Sw", "fluids/So", "fluids/Sg",
        "rpm_inputs/Kmatrix", "rpm_inputs/Gmatrix", "rpm_inputs/rho_matrix", "rpm_inputs/Kfluid", "rpm_inputs/rho_fluid",
        "truth/Kdry", "truth/Gdry", "truth/Ksat", "truth/rho_sat", "truth/Vp", "truth/Vs",
    ]
    meta = json.loads((Path(root) / "metadata/model.json").read_text(encoding="utf-8"))
    scenario = meta["scenario"]
    common += (
        ["mineralogy/calcite", "mineralogy/dolomite", "mineralogy/clay"]
        if scenario == "buzios" else
        ["mineralogy/quartz", "mineralogy/clay", "mineralogy/calcite", "diagenesis/cement_fraction", "fluids/gas_probability"]
    )
    arrays = {path: _load(root, path) for path in common}
    output = {path: [] for path in common}
    for _ in range(n_traces):
        ix = int(rng.integers(0, nx))
        iy = int(rng.integers(0, ny))
        valid = mask[ix, iy, :].astype(bool)
        if not valid.any():
            continue
        for path, array in arrays.items():
            output[path].append(array[ix, iy, :][valid])
    return scenario, {path: np.concatenate(values) for path, values in output.items() if values}


def validate_npy(root, output_json=None, n_traces=180):
    root = Path(root)
    meta = json.loads((root / "metadata/model.json").read_text(encoding="utf-8"))
    scenario, sample = _sample(root, n_traces, int(meta["seed"]) + 991)
    phi = sample["pore_system/phi"]
    vp = sample["truth/Vp"]
    vs = sample["truth/Vs"]
    rho = sample["truth/rho_sat"]
    facies = sample["geology/facies"].astype(int)
    pc, pr, ps = sample["pore_system/pore_compliant"], sample["pore_system/pore_reference"], sample["pore_system/pore_stiff"]
    ac, ar, ast = sample["pore_system/aspect_ratio_compliant"], sample["pore_system/aspect_ratio_reference"], sample["pore_system/aspect_ratio_stiff"]
    sw, so, sg = sample["fluids/Sw"], sample["fluids/So"], sample["fluids/Sg"]
    minerals = (
        np.stack([sample["mineralogy/calcite"], sample["mineralogy/dolomite"], sample["mineralogy/clay"]], axis=-1)
        if scenario == "buzios" else
        np.stack([sample["mineralogy/quartz"], sample["mineralogy/clay"], sample["mineralogy/calcite"]], axis=-1)
    )
    metrics = {
        "sample_count": int(phi.size),
        "mineral_closure_max_abs_error": float(np.max(np.abs(minerals.sum(-1) - 1))),
        "fluid_closure_max_abs_error": float(np.max(np.abs(sw + so + sg - 1))),
        "pore_closure_max_abs_error": float(np.max(np.abs(pc + pr + ps - 1))),
        "aspect_ratio_order_fraction": float(np.mean((ac < ar) & (ar < ast))),
        "vp_min_m_s": float(vp.min()), "vp_max_m_s": float(vp.max()),
        "vs_min_m_s": float(vs.min()), "rho_min_kg_m3": float(rho.min()), "rho_max_kg_m3": float(rho.max()),
    }
    rho_calc = (1 - phi) * sample["rpm_inputs/rho_matrix"] + phi * sample["rpm_inputs/rho_fluid"]
    metrics["density_mass_balance_max_abs_kg_m3"] = float(np.max(np.abs(rho_calc - rho)))
    vp_calc = np.sqrt((sample["truth/Ksat"] + 4 * sample["truth/Gdry"] / 3) / rho)
    vs_calc = np.sqrt(sample["truth/Gdry"] / rho)
    metrics["vp_reconstruction_max_abs_m_s"] = float(np.max(np.abs(vp_calc - vp)))
    metrics["vs_reconstruction_max_abs_m_s"] = float(np.max(np.abs(vs_calc - vs)))
    metrics.update(cross_property_metrics(
        phi, vp, vs, rho, facies,
        confidence=sample["geology/facies_confidence"],
        entropy=sample["geology/facies_entropy"],
    ))
    if scenario == "buzios":
        metrics["corr_dolomite_rho_matrix"] = corr(sample["mineralogy/dolomite"], sample["rpm_inputs/rho_matrix"])
        metrics["buzios_reference"] = {
            "source": "11 real Buzios wells; 16,585 simultaneous QC-valid DT-DTS-RHOB samples",
            "corr_rho_vp": 0.8436616957,
            "corr_rho_vs": 0.8275109956,
            "corr_vp_vs": 0.9220030879,
            "median_rho_kg_m3": 2575.0,
            "median_vp_m_s": 5233.0,
            "median_vs_m_s": 2962.0,
        }
        metrics["median_rho_kg_m3"] = float(np.median(rho))
        metrics["median_vp_m_s"] = float(np.median(vp))
        metrics["median_vs_m_s"] = float(np.median(vs))
    else:
        metrics["corr_cement_Kdry"] = corr(sample["diagenesis/cement_fraction"], sample["truth/Kdry"])
        metrics["corr_Sg_Kfluid"] = corr(sg, sample["rpm_inputs/Kfluid"])

    gates = []

    def gate(name, condition, value):
        gates.append({"name": name, "pass": bool(condition), "value": value})

    gate("mineral_closure", metrics["mineral_closure_max_abs_error"] < 2e-5, metrics["mineral_closure_max_abs_error"])
    gate("fluid_closure", metrics["fluid_closure_max_abs_error"] < 2e-5, metrics["fluid_closure_max_abs_error"])
    gate("pore_closure", metrics["pore_closure_max_abs_error"] < 2e-5, metrics["pore_closure_max_abs_error"])
    gate("aspect_ratio_order", metrics["aspect_ratio_order_fraction"] > 0.999, metrics["aspect_ratio_order_fraction"])
    gate("velocity_physical", metrics["vp_min_m_s"] > 1200 and metrics["vs_min_m_s"] > 500 and metrics["vp_max_m_s"] < 8500, [metrics["vp_min_m_s"], metrics["vp_max_m_s"], metrics["vs_min_m_s"]])
    gate("density_physical", 1600 < metrics["rho_min_kg_m3"] < 3100 and metrics["rho_max_kg_m3"] < 3200, [metrics["rho_min_kg_m3"], metrics["rho_max_kg_m3"]])
    gate("mass_balance", metrics["density_mass_balance_max_abs_kg_m3"] < 2e-3, metrics["density_mass_balance_max_abs_kg_m3"])
    gate("elastic_reconstruction", metrics["vp_reconstruction_max_abs_m_s"] < 2e-3 and metrics["vs_reconstruction_max_abs_m_s"] < 2e-3, [metrics["vp_reconstruction_max_abs_m_s"], metrics["vs_reconstruction_max_abs_m_s"]])
    add_cross_property_gates(metrics, gate)
    if scenario == "buzios":
        gate("dolomite_heavier_matrix", metrics["corr_dolomite_rho_matrix"] > 0.15, metrics["corr_dolomite_rho_matrix"])
        # Real-log calibration gates.  They are deliberately intervals rather
        # than equality targets: the benchmark must remain capable of plausible
        # out-of-distribution sampling while reproducing the observed trends.
        gate("buzios_rho_vp_real_log_envelope", 0.74 <= metrics["corr_vp_rho_global"] <= 0.94, metrics["corr_vp_rho_global"])
        gate("buzios_rho_vs_real_log_envelope", 0.72 <= metrics["corr_vs_rho_global"] <= 0.93, metrics["corr_vs_rho_global"])
        gate("buzios_vp_vs_real_log_envelope", 0.84 <= metrics["corr_vp_vs_global"] <= 0.97, metrics["corr_vp_vs_global"])
        gate("buzios_median_rho_match", abs(metrics["median_rho_kg_m3"] - 2575.0) <= 160.0, metrics["median_rho_kg_m3"])
        gate("buzios_median_vp_match", abs(metrics["median_vp_m_s"] - 5233.0) <= 220.0, metrics["median_vp_m_s"])
        gate("buzios_median_vs_match", abs(metrics["median_vs_m_s"] - 2962.0) <= 180.0, metrics["median_vs_m_s"])
    else:
        gate("cement_stiffening", metrics["corr_cement_Kdry"] > 0.10, metrics["corr_cement_Kdry"])
        gate("gas_softens_fluid", metrics["corr_Sg_Kfluid"] < -0.20, metrics["corr_Sg_Kfluid"])
    if (root / "seismic/time/FULL.npy").exists():
        present = all((root / f"seismic/time/{name}.npy").exists() for name in ["PS01", "PS02", "PS03", "PS04", "PS05", "FULL"])
        gate("seismic_products", present, present)
    report = {"model_root": str(root), "benchmark_version": "8.0", "status": "PASS" if all(g["pass"] for g in gates) else "FAIL", "metrics": metrics, "gates": gates}
    if output_json:
        Path(output_json).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
