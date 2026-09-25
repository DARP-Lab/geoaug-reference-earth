from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import h5py
import numpy as np

from .config import ScenarioConfig, dump_resolved_config
from .constants import BUZIOS_FACIES, SEAL_FACIES
from .fields import correlated_field_2d, correlated_field_3d_to_npy, logistic, sample_strat_field, softmax
from .physics import add_elastic_derived, carbonate_truth, seal_truth


FLOAT_VARS_COMMON = {
    "geology/top_depth_m": ("m TVDSS", "coordinate", "Reservoir top surface."),
    "geology/base_depth_m": ("m TVDSS", "coordinate", "Reservoir base surface."),
    "pore_system/phi": ("fraction", "input", "Total/effective benchmark porosity used by the truth physics."),
    "pore_system/pore_compliant": ("fraction", "input", "Fraction of compliant pore family; closes with reference and stiff families."),
    "pore_system/pore_reference": ("fraction", "input", "Fraction of reference/intermediate pore family."),
    "pore_system/pore_stiff": ("fraction", "input", "Fraction of stiff pore family."),
    "pore_system/aspect_ratio_compliant": ("dimensionless", "input", "DEM-ready aspect ratio for compliant pore family."),
    "pore_system/aspect_ratio_reference": ("dimensionless", "input", "DEM-ready aspect ratio for reference pore family."),
    "pore_system/aspect_ratio_stiff": ("dimensionless", "input", "DEM-ready aspect ratio for stiff pore family."),
    "pore_system/critical_phi": ("fraction", "input", "Critical-porosity field derived from geology/pore system."),
    "fluids/Sw": ("fraction", "input", "Brine saturation."),
    "fluids/So": ("fraction", "input", "Oil saturation."),
    "fluids/Sg": ("fraction", "input", "Gas saturation."),
    "rpm_inputs/Kmatrix": ("Pa", "input", "Effective solid-matrix bulk modulus."),
    "rpm_inputs/Gmatrix": ("Pa", "input", "Effective solid-matrix shear modulus."),
    "rpm_inputs/rho_matrix": ("kg/m3", "input", "Effective solid-matrix density."),
    "rpm_inputs/Kfluid": ("Pa", "input", "Effective pore-fluid bulk modulus (Reuss/Wood mixture)."),
    "rpm_inputs/rho_fluid": ("kg/m3", "input", "Effective pore-fluid density."),
    "truth/Kdry": ("Pa", "truth", "Ground-truth dry bulk modulus."),
    "truth/Gdry": ("Pa", "truth", "Ground-truth dry shear modulus."),
    "truth/Ksat": ("Pa", "truth", "Ground-truth saturated bulk modulus."),
    "truth/rho_sat": ("kg/m3", "truth", "Ground-truth saturated bulk density."),
    "truth/Vp": ("m/s", "truth", "Ground-truth P-wave velocity."),
    "truth/Vs": ("m/s", "truth", "Ground-truth S-wave velocity."),
    "truth/Ip": ("kg/(m2 s)", "derived", "P-wave acoustic impedance Vp*rho."),
    "truth/Is": ("kg/(m2 s)", "derived", "S-wave impedance Vs*rho."),
    "truth/VpVs": ("dimensionless", "derived", "Vp/Vs ratio."),
}


def _regular_axis(vmin: float, vmax: float, spacing: float) -> np.ndarray:
    start = math.floor(vmin / spacing) * spacing
    stop = math.ceil(vmax / spacing) * spacing
    n = int(round((stop - start) / spacing)) + 1
    return start + spacing * np.arange(n, dtype=np.float64)


def _surface_geometry(config: ScenarioConfig, rng: np.random.Generator):
    g = config.grid
    nx, ny = int(g["nx"]), int(g["ny"])
    dx, dy = float(g["dx_m"]), float(g["dy_m"])
    x = np.arange(nx, dtype=np.float64) * dx
    y = np.arange(ny, dtype=np.float64) * dy
    xx, yy = np.meshgrid(x, y, indexing="ij")
    Lx, Ly = float(g["extent_x_m"]), float(g["extent_y_m"])
    if config.scenario == "buzios":
        s1 = correlated_field_2d((nx, ny), (520.0, 440.0), dx, dy, rng)
        s2 = correlated_field_2d((nx, ny), (650.0, 520.0), dx, dy, rng)
        top = 4860.0 + 38.0 * np.sin(2*np.pi*xx/2200.0 + 0.2) * np.cos(2*np.pi*yy/1800.0) + 18.0 * (yy / max(Ly, 1.0)) + 12.0*s1
        mound = (
            18.0*np.exp(-((xx-0.28*Lx)/420.0)**2-((yy-0.68*Ly)/520.0)**2)
            + 16.0*np.exp(-((xx-0.71*Lx)/560.0)**2-((yy-0.31*Ly)/430.0)**2)
            + 10.0*np.exp(-((xx-0.53*Lx)/350.0)**2-((yy-0.52*Ly)/350.0)**2)
        )
        thickness = 300.0 + 25.0*np.cos(2*np.pi*xx/1900.0 - 0.4)*np.sin(2*np.pi*yy/2400.0) + mound + 8.0*s2
        thickness = np.clip(thickness, 250.0, 365.0)
        shrub_map = np.maximum.reduce([
            np.exp(-((xx-0.18*Lx)/300.0)**2-((yy-0.27*Ly)/380.0)**2),
            np.exp(-((xx-0.53*Lx)/420.0)**2-((yy-0.61*Ly)/360.0)**2),
            np.exp(-((xx-0.81*Lx)/340.0)**2-((yy-0.36*Ly)/420.0)**2),
        ]).astype(np.float32)
        reworked_map = np.maximum.reduce([
            np.exp(-((xx-0.32*Lx)/620.0)**2-((yy-0.76*Ly)/430.0)**2),
            np.exp(-((xx-0.72*Lx)/700.0)**2-((yy-0.70*Ly)/520.0)**2),
        ]).astype(np.float32)
        auxiliary = {"shrub_map": shrub_map, "reworked_map": reworked_map}
    else:
        s1 = correlated_field_2d((nx, ny), (800.0, 600.0), dx, dy, rng)
        s2 = correlated_field_2d((nx, ny), (950.0, 760.0), dx, dy, rng)
        top = 4320.0 + 0.018*xx + 0.010*yy + 28.0*np.sin(2*np.pi*yy/2500.0 + 0.3) + 10.0*s1
        thickness = 240.0 + 20.0*np.sin(2*np.pi*xx/2200.0)*np.cos(2*np.pi*yy/2800.0) + 7.0*s2
        thickness = np.clip(thickness, 205.0, 290.0)
        auxiliary = {}
    base = top + thickness
    return x, y, top.astype(np.float32), base.astype(np.float32), auxiliary


def _latent_specs(scenario: str):
    if scenario == "buzios":
        return {
            "facies_a": (120.0, 120.0, 5.0),
            "facies_b": (180.0, 150.0, 8.0),
            "diagenesis": (190.0, 180.0, 8.0),
            "mineral": (150.0, 140.0, 6.0),
            "fluid": (280.0, 250.0, 12.0),
            "pore": (110.0, 100.0, 5.0),
            "micro": (80.0, 80.0, 3.5),
        }
    return {
        "facies_a": (120.0, 70.0, 4.0),
        "facies_b": (210.0, 110.0, 7.0),
        "compaction": (280.0, 160.0, 11.0),
        "cement": (190.0, 105.0, 7.0),
        "fluid": (340.0, 210.0, 13.0),
        "pore": (110.0, 65.0, 4.0),
        "micro": (70.0, 45.0, 3.0),
    }


def _generate_latents(config: ScenarioConfig, temp_dir: Path, rng: np.random.Generator):
    temp_dir.mkdir(parents=True, exist_ok=True)
    g = config.grid
    nx, ny = int(g["nx"]), int(g["ny"])
    ds = float(g["latent_ds_m"])
    ns = int(round(float(g["reference_thickness_m"]) / ds)) + 1
    shape = (nx, ny, ns)
    spacing = (float(g["dx_m"]), float(g["dy_m"]), ds)
    paths = {}
    for name, ranges in _latent_specs(config.scenario).items():
        path = temp_dir / f"latent_{name}.npy"
        correlated_field_3d_to_npy(path, shape, ranges, spacing, rng, coarsen_xy=(2 if config.scenario=="buzios" else 3))
        paths[name] = path
    return paths


def _h5_dataset(h5, path, shape, dtype, chunks=None, fillvalue=None, units=None, role=None, description=None):
    if path in h5:
        return h5[path]
    parent, name = path.rsplit("/", 1)
    group = h5.require_group(parent)
    kwargs = {"shape": shape, "dtype": dtype}
    if chunks is not None:
        kwargs["chunks"] = chunks
    if fillvalue is not None:
        kwargs["fillvalue"] = fillvalue
    ds = group.create_dataset(name, **kwargs)
    if units is not None: ds.attrs["units"] = units
    if role is not None: ds.attrs["role"] = role
    if description is not None: ds.attrs["description"] = description
    return ds


def _create_volume_datasets(h5, scenario, shape3):
    nx, ny, nz = shape3
    c3 = (nx, ny, min(24,nz))
    _h5_dataset(h5, "geology/reservoir_mask", shape3, np.uint8, c3, 0, "boolean", "coordinate", "1 inside reservoir interval, 0 outside.")
    _h5_dataset(h5, "geology/facies", shape3, np.int16, c3, -1, "class index", "input", "Lithofacies class; -1 outside reservoir.")
    _h5_dataset(h5, "geology/zone", shape3, np.int16, c3, -1, "zone code", "input", "Stratigraphic zone code.")
    _h5_dataset(h5, "geology/depositional_element", shape3, np.int16, c3, -1, "class index", "input", "Depositional-element class.")
    for path, (units, role, desc) in FLOAT_VARS_COMMON.items():
        if path.startswith("geology/"):
            continue
        _h5_dataset(h5, path, shape3, np.float32, c3, np.nan, units, role, desc)
    if scenario == "buzios":
        extras = {
            "mineralogy/calcite": ("fraction","input","Calcite fraction of solid matrix."),
            "mineralogy/dolomite": ("fraction","input","Dolomite fraction of solid matrix."),
            "mineralogy/clay": ("fraction","input","Clay/shale fraction of solid matrix."),
            "diagenesis/diagenesis_index": ("dimensionless","input","Regional diagenetic state, approximately -1 to +1."),
            "diagenesis/cementation_index": ("dimensionless","input","Frame-cementation state used by truth operator."),
            "diagenesis/patch_saturation_index": ("fraction","truth","Patchiness blend used only by carbonate truth operator."),
        }
    else:
        extras = {
            "mineralogy/quartz": ("fraction","input","Quartz fraction of solid matrix."),
            "mineralogy/clay": ("fraction","input","Clay/shale fraction of solid matrix."),
            "mineralogy/calcite": ("fraction","input","Calcite cement fraction of solid matrix."),
            "diagenesis/compaction_index": ("dimensionless","input","Regional compaction state."),
            "diagenesis/cement_fraction": ("fraction","input","Calcite cement fraction controlling frame stiffening."),
            "diagenesis/stress_index": ("dimensionless","input","Dimensionless effective contact-stress proxy."),
            "fluids/gas_probability": ("fraction","input","Continuous gas-proneness field used to partition hydrocarbon saturation."),
        }
    for path,(units,role,desc) in extras.items():
        _h5_dataset(h5, path, shape3, np.float32, c3, np.nan, units, role, desc)


def _write_common_links(h5):
    rpm = h5.require_group("rpm_inputs")
    links = {
        "phi": "/pore_system/phi",
        "Sw": "/fluids/Sw", "So": "/fluids/So", "Sg": "/fluids/Sg",
        "pore_compliant": "/pore_system/pore_compliant",
        "pore_reference": "/pore_system/pore_reference",
        "pore_stiff": "/pore_system/pore_stiff",
        "aspect_ratio_compliant": "/pore_system/aspect_ratio_compliant",
        "aspect_ratio_reference": "/pore_system/aspect_ratio_reference",
        "aspect_ratio_stiff": "/pore_system/aspect_ratio_stiff",
    }
    for name, target in links.items():
        if name not in rpm:
            rpm[name] = h5[target]


def _buzios_facies_scores(tau, fa, fb, shrub, reworked):
    s=2.0*np.pi*tau
    fine=1.55*np.sin(13.0*s + 0.7)+0.75*np.sin(7.0*s-0.3)
    return np.stack((
        -0.60 + 0.55*na.cos(s)+0.42*fa-0.25*shrub+0.14*fine,
        0.20 + 0.20*np.sin(s)+0.12*fa+0.22*reworked+0.12*fine,
        -0.10+1.55*shrub+0.18*fb-0.20*np.abs(tau-0.40)+0.08*fine,
        -0.30+1.85*shrub+0.28*fa+0.20*tau+0.12*fine,
        0.10+0.70*np.exp(-((tau-0.18)/0.13)**2)+0.40*nt.exp(-((tau-0.76)/0.18)**2)+p.sin(s)*0.11+0.25*reworked,
        -0.05+0.85*np.cos(s0+1.3)+0.35*reworked-0.12*fb+0.13*fine,
    ),axis=-1)

def _buzios_chunk(x,y,z_values,top,base,aux,latents,inside):
    #x... [base64 content continues]...