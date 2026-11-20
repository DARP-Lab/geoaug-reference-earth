from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np

try:  # HDF5 is optional; the NPY backend is the recommended release backend.
    import h5py
except ImportError:  # pragma: no cover - exercised only when the HDF5 backend is requested.
    h5py = None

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


def _weighted_reference(weights: np.ndarray, reference_values) -> np.ndarray:
    """Blend facies reference values continuously instead of selecting after argmax.

    ``weights`` has shape ``(..., n_facies)``.  Keeping the hard facies label for
    interpretation while using these soft weights for properties removes the
    artificial discontinuities diagnosed in the preceding release.
    """
    values = np.asarray(reference_values, dtype=np.float32)
    return np.sum(weights * values, axis=-1, dtype=np.float32)


def _facies_state(scores: np.ndarray, temperature: float):
    weights = softmax(scores / np.float32(temperature)).astype(np.float32)
    facies = np.argmax(weights, axis=-1).astype(np.int16)
    confidence = np.max(weights, axis=-1).astype(np.float32)
    entropy = -np.sum(weights * np.log(np.maximum(weights, 1.0e-7)), axis=-1)
    entropy /= np.log(weights.shape[-1])
    return facies, weights, confidence, entropy.astype(np.float32)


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
            # Independent, spatially correlated frame fields.  These represent
            # unresolved pore geometry/diagenesis variability observed in the
            # Buzios wells and prevent Kdry and Gdry from becoming deterministic
            # functions of porosity and density.
            "frame_common": (200.0, 200.0, 3.0),
            "frame_bulk": (250.0, 250.0, 4.0),
            "frame_shear": (170.0, 170.0, 2.5),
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
    _h5_dataset(h5, "geology/facies_confidence", shape3, np.float32, c3, np.nan, "fraction", "diagnostic", "Maximum soft facies membership probability.")
    _h5_dataset(h5, "geology/facies_entropy", shape3, np.float32, c3, np.nan, "normalized entropy", "diagnostic", "Normalized entropy of soft facies membership; 0 is hard and 1 is maximally mixed.")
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
            "diagenesis/frame_common_index": ("standardized index","input","Spatially correlated dry-frame variability shared by bulk and shear moduli."),
            "diagenesis/frame_bulk_index": ("standardized index","input","Independent dry-frame variability applied to bulk modulus."),
            "diagenesis/frame_shear_index": ("standardized index","input","Independent dry-frame variability applied to shear modulus."),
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
        "critical_phi": "/pore_system/critical_phi",
        "facies": "/geology/facies", "zone": "/geology/zone",
    }
    for name,target in links.items():
        if name not in rpm:
            rpm[name] = h5[target]


def _buzios_chunk(x, y, z_values, top, base, aux, latents, inside):
    xx, yy = np.meshgrid(x, y, indexing="ij")
    zz = z_values[None,None,:]
    thickness = base - top
    tau = (zz - top[...,None]) / thickness[...,None]
    tau_clip = np.clip(tau,0,1).astype(np.float32)
    fields = {name: sample_strat_field(arr, tau_clip) for name,arr in latents.items()}
    s_m = tau_clip * 330.0
    lower = logistic((tau_clip-0.64)/0.06)
    upper = logistic((0.30-tau_clip)/0.07)
    shrubs = aux["shrub_map"][...,None] * np.exp(-((tau_clip-0.58)/0.30)**2)
    reworked = aux["reworked_map"][...,None] * np.exp(-((tau_clip-0.72)/0.34)**2)
    cyclic = np.sin(2*np.pi*s_m/58.0 + 0.7*np.sin(2*np.pi*xx[...,None]/950.0))
    fa, fb = fields["facies_a"], fields["facies_b"]
    dia = np.tanh(fields["diagenesis"] + 0.15*fb).astype(np.float32)
    scores = np.stack((
        -0.10 + 0.65*upper + 0.48*dia - 0.32*lower + 0.20*fa,
        0.05 + 0.90*lower + 0.35*reworked - 0.18*dia + 0.15*fb,
        -0.08 + 0.42*upper + 0.62*shrubs + 0.38*dia - 0.10*fa,
        -0.20 + 1.00*lower + 1.05*shrubs - 0.42*dia + 0.15*fa,
        0.05 + 0.82*upper - 0.32*lower - 0.30*fa + 0.10*fb,
        -0.12 + 0.95*lower + 0.62*reworked + 0.20*cyclic - 0.08*dia,
    ), axis=-1)
    facies, facies_weights, facies_confidence, facies_entropy = _facies_state(scores, temperature=0.25)
    zone = np.where(tau_clip < 1/3, 100, np.where(tau_clip < 2/3, 200, 300)).astype(np.int16)
    depositional = np.where(shrubs > 0.45, 1, np.where(reworked > 0.45, 2, 0)).astype(np.int16)

    base_phi=np.array([0.065,0.130,0.060,0.180,0.080,0.158],dtype=np.float32)
    phi = _weighted_reference(facies_weights, base_phi) + 0.018*fields["micro"] + 0.024*lower - 0.008*upper - 0.012*np.maximum(dia,0)
    phi=np.clip(phi,0.025,0.30).astype(np.float32)
    base_sw=np.array([0.52,0.38,0.54,0.33,0.60,0.36],dtype=np.float32)
    sw=np.clip(_weighted_reference(facies_weights, base_sw) + 0.055*fields["fluid"] + 0.025*upper - 0.020*lower,0.16,0.94).astype(np.float32)
    so=(1.0-sw).astype(np.float32); sg=np.zeros_like(sw)

    clay_mean=np.array([0.05,0.04,0.07,0.03,0.18,0.06],dtype=np.float32)
    dolo_mean=np.array([0.28,0.20,0.32,0.10,0.25,0.11],dtype=np.float32)
    mineral_lat=np.tanh(fields["mineral"])
    clay=np.clip(_weighted_reference(facies_weights, clay_mean) + 0.022*mineral_lat + 0.010*upper,0.005,0.30)
    dolomite=np.clip(_weighted_reference(facies_weights, dolo_mean) + 0.050*mineral_lat + 0.020*np.maximum(dia,0),0.0,0.50)
    calcite=np.clip(1.0-clay-dolomite,0.42,0.995)
    total=calcite+dolomite+clay
    calcite=(calcite/total).astype(np.float32); dolomite=(dolomite/total).astype(np.float32); clay=(clay/total).astype(np.float32)

    pore_lat=np.tanh(fields["pore"])
    logits=np.stack((
        _weighted_reference(facies_weights, [1.2,0.2,1.4,-0.2,1.5,0.1])+0.32*dia+0.18*pore_lat,
        _weighted_reference(facies_weights, [0.8,1.2,0.7,0.8,0.8,1.0])-0.08*fa-0.10*pore_lat,
        _weighted_reference(facies_weights, [-0.3,0.5,-0.4,1.5,-0.5,1.2])+0.30*shrubs+0.16*pore_lat,
    ),axis=-1)
    pores=softmax(logits).astype(np.float32)
    pc,pr,ps=np.moveaxis(pores,-1,0)
    ac=np.clip(_weighted_reference(facies_weights, [0.018,0.022,0.015,0.030,0.014,0.026])*np.exp(0.16*pore_lat-0.08*dia),0.008,0.060)
    ar=np.clip(_weighted_reference(facies_weights, [0.12,0.15,0.11,0.18,0.10,0.17])+0.024*pore_lat,0.07,0.28)
    ast=np.clip(_weighted_reference(facies_weights, [0.55,0.62,0.52,0.72,0.50,0.68])+0.075*pore_lat+0.03*dia,0.32,0.90)
    ar=np.maximum(ar,ac+0.035).astype(np.float32); ast=np.maximum(ast,ar+0.18).astype(np.float32)

    minerals=np.stack((calcite,dolomite,clay),axis=-1)
    frame_common=fields["frame_common"].astype(np.float32)
    frame_bulk=fields["frame_bulk"].astype(np.float32)
    frame_shear=fields["frame_shear"].astype(np.float32)
    truth=add_elastic_derived(carbonate_truth(
        phi,sw,so,minerals,pores,dia,
        frame_common_index=frame_common,
        frame_bulk_index=frame_bulk,
        frame_shear_index=frame_shear,
    ))
    data={
        "facies":facies,"facies_confidence":facies_confidence,"facies_entropy":facies_entropy,
        "zone":zone,"depositional_element":depositional,
        "phi":phi,"pore_compliant":pc,"pore_reference":pr,"pore_stiff":ps,
        "aspect_ratio_compliant":ac.astype(np.float32),"aspect_ratio_reference":ar,"aspect_ratio_stiff":ast,
        "Sw":sw,"So":so,"Sg":sg,"calcite":calcite,"dolomite":dolomite,"clay":clay,
        "diagenesis_index":dia,
        "frame_common_index":frame_common,
        "frame_bulk_index":frame_bulk,
        "frame_shear_index":frame_shear,
    }
    data.update(truth)
    for key,val in data.items():
        if val.ndim==3:
            if np.issubdtype(val.dtype,np.floating):
                val[~inside]=np.nan
            else:
                val[~inside]=-1
    return data


def _seal_sand_intensity(x, y, tau, fa):
    xx, yy = np.meshgrid(x,y,indexing="ij")
    xxx=xx[...,None]; yyy=yy[...,None]
    sand=np.zeros_like(tau,dtype=np.float32)
    packages=(
        (0.16,650.0,0.26,95.0,1350.0,0.0,550.0),
        (0.30,1450.0,0.42,115.0,1500.0,1.0,620.0),
        (0.45,2350.0,0.60,125.0,1650.0,2.0,700.0),
        (0.60,3150.0,0.35,145.0,1450.0,2.8,740.0),
        (0.74,4050.0,0.68,155.0,1750.0,3.7,760.0),
        (0.87,4700.0,0.48,125.0,1300.0,4.5,650.0),
    )
    Ly=max(float(y[-1]),600.0)
    for ct,x0,yfrac,width,wavelength,phase,lobe_scale in packages:
        y0=yfrac*Ly
        y_center=y0+220.0*np.sin(2*np.pi*xxx/wavelength+phase)
        channel=np.exp(-((yyy-y_center)/width)**2)
        package=np.exp(-((tau-ct)/0.085)**2)
        lobe=np.exp(-((xxx-x0)/lobe_scale)**2-((yyy-y0)/(0.75*lobe_scale))**2)
        sand=np.maximum(sand,package*np.maximum(channel,0.85*lobe))
    return np.clip(sand+0.05*fa,0,1.2).astype(np.float32)


def _seal_chunk(x, y, z_values, top, base, latents, inside):
    xx,yy=np.meshgrid(x,y,indexing="ij"); zz=z_values[None,None,:]
    thickness=base-top; tau=(zz-top[...,None])/thickness[...,None]; tau_clip=np.clip(tau,0,1).astype(np.float32)
    fields={name:sample_strat_field(arr,tau_clip) for name,arr in latents.items()}
    fa,fb=fields["facies_a"],fields["facies_b"]
    sand=_seal_sand_intensity(x,y,tau_clip,fa)
    s_m=tau_clip*250.0
    thin=0.18*np.sin(2*np.pi*s_m/12.0+2*np.pi*yy[...,None]/850.0)
    comp=np.tanh(fields["compaction"]+0.55*tau_clip-0.1*fa).astype(np.float32)
    cement_lat=np.tanh(fields["cement"])
    sand_score=2.25*sand+thin+0.22*fa
    scores=np.stack((
        1.38*sand_score-0.50*cement_lat+0.12*fb,
        1.10*sand_score+0.90*cement_lat+0.10*fb,
        0.25+0.90*sand_score+0.40*fa+0.10*fb,
        0.22+0.22*sand_score+0.70*fa-0.08*fb,
        0.62-1.28*sand_score-0.12*fa+0.12*fb,
    ),axis=-1)
    facies, facies_weights, facies_confidence, facies_entropy = _facies_state(scores, temperature=0.35)
    zone=(1+np.minimum((tau_clip*4).astype(np.int16),3)).astype(np.int16)
    depositional=np.where(sand>0.68,1,np.where(sand>0.30,2,0)).astype(np.int16)

    phi_mean=np.array([0.225,0.145,0.190,0.165,0.145],dtype=np.float32)
    phi=_weighted_reference(facies_weights,phi_mean)+0.027*fields["micro"]-0.014*tau_clip-0.016*np.maximum(comp,0)-0.012*np.maximum(cement_lat,0)
    phi=np.clip(phi,0.025,0.32).astype(np.float32)
    vsh_mean=np.array([0.08,0.12,0.38,0.66,0.88],dtype=np.float32)
    vsh=np.clip(_weighted_reference(facies_weights,vsh_mean)+0.050*fa+0.030*fields["micro"],0.01,0.97).astype(np.float32)
    cement_mean=np.array([0.012,0.095,0.038,0.020,0.010],dtype=np.float32)
    cement=np.clip(_weighted_reference(facies_weights,cement_mean)+0.024*cement_lat+0.008*np.maximum(comp,0),0.0,0.18).astype(np.float32)
    clay=((1.0-cement)*vsh).astype(np.float32); quartz=((1.0-cement)*(1.0-vsh)).astype(np.float32); calcite=cement.copy()
    total=quartz+clay+calcite; quartz/=total; clay/=total; calcite/=total

    sw_mean=np.array([0.34,0.40,0.48,0.70,0.96],dtype=np.float32)
    sw=np.clip(_weighted_reference(facies_weights,sw_mean)+0.065*fields["fluid"]+0.025*tau_clip,0.16,1.0).astype(np.float32)
    gas_prob=np.clip(sand*np.exp(-((tau_clip-0.53)/0.21)**2)*(0.25+0.75*xx[...,None]/max(float(x[-1]),600.0))+0.06*fields["fluid"],0,1).astype(np.float32)
    hc=(1.0-sw).astype(np.float32); gas_frac=logistic(6.0*(gas_prob-0.52)).astype(np.float32)
    sg=(hc*gas_frac).astype(np.float32); so=(hc-sg).astype(np.float32)

    pore_lat=np.tanh(fields["pore"])
    logits=np.stack((
        _weighted_reference(facies_weights,[0.0,-0.1,0.35,0.85,1.15])+0.32*pore_lat+0.15*vsh,
        _weighted_reference(facies_weights,[1.25,0.75,1.05,0.80,0.55])-0.14*pore_lat,
        _weighted_reference(facies_weights,[0.30,1.30,0.55,0.25,0.10])+2.1*cement+0.12*comp,
    ),axis=-1)
    pores=softmax(logits).astype(np.float32); pc,pr,ps=np.moveaxis(pores,-1,0)
    ac=np.clip(_weighted_reference(facies_weights,[0.035,0.028,0.045,0.035,0.025])*np.exp(0.16*pore_lat),0.012,0.08)
    ar=np.clip(_weighted_reference(facies_weights,[0.20,0.16,0.18,0.14,0.10])+0.030*pore_lat,0.08,0.30)
    ast=np.clip(_weighted_reference(facies_weights,[0.46,0.62,0.50,0.40,0.34])+0.7*cement+0.060*comp,0.30,0.85)
    ar=np.maximum(ar,ac+0.045).astype(np.float32); ast=np.maximum(ast,ar+0.16).astype(np.float32)

    minerals=np.stack((quartz,clay,calcite),axis=-1)
    truth=add_elastic_derived(seal_truth(phi,sw,so,sg,minerals,cement,comp))
    data={
        "facies":facies,"facies_confidence":facies_confidence,"facies_entropy":facies_entropy,
        "zone":zone,"depositional_element":depositional,
        "phi":phi,"pore_compliant":pc,"pore_reference":pr,"pore_stiff":ps,
        "aspect_ratio_compliant":ac.astype(np.float32),"aspect_ratio_reference":ar,"aspect_ratio_stiff":ast,
        "Sw":sw,"So":so,"Sg":sg,"quartz":quartz.astype(np.float32),"clay":clay.astype(np.float32),"calcite":calcite.astype(np.float32),
        "compaction_index":comp,"cement_fraction":cement,"gas_probability":gas_prob,
    }
    data.update(truth)
    for key,val in data.items():
        if val.ndim==3:
            if np.issubdtype(val.dtype,np.floating): val[~inside]=np.nan
            else: val[~inside]=-1
    return data


def _write_chunk(h5, scenario, start, stop, data, inside):
    zslice=np.s_[:,:,start:stop]
    h5["geology/reservoir_mask"][zslice]=inside.astype(np.uint8)
    h5["geology/facies"][zslice]=data["facies"]
    h5["geology/facies_confidence"][zslice]=data["facies_confidence"]
    h5["geology/facies_entropy"][zslice]=data["facies_entropy"]
    h5["geology/zone"][zslice]=data["zone"]
    h5["geology/depositional_element"][zslice]=data["depositional_element"]
    mapping={
        "pore_system/phi":"phi","pore_system/pore_compliant":"pore_compliant","pore_system/pore_reference":"pore_reference","pore_system/pore_stiff":"pore_stiff",
        "pore_system/aspect_ratio_compliant":"aspect_ratio_compliant","pore_system/aspect_ratio_reference":"aspect_ratio_reference","pore_system/aspect_ratio_stiff":"aspect_ratio_stiff","pore_system/critical_phi":"critical_phi",
        "fluids/Sw":"Sw","fluids/So":"So","fluids/Sg":"Sg",
        "rpm_inputs/Kmatrix":"Kmatrix","rpm_inputs/Gmatrix":"Gmatrix","rpm_inputs/rho_matrix":"rho_matrix","rpm_inputs/Kfluid":"Kfluid","rpm_inputs/rho_fluid":"rho_fluid",
        "truth/Kdry":"Kdry","truth/Gdry":"Gdry","truth/Ksat":"Ksat","truth/rho_sat":"rho_sat","truth/Vp":"Vp","truth/Vs":"Vs","truth/Ip":"Ip","truth/Is":"Is","truth/VpVs":"VpVs",
    }
    if scenario=="buzios":
        mapping.update({
            "mineralogy/calcite":"calcite","mineralogy/dolomite":"dolomite","mineralogy/clay":"clay",
            "diagenesis/diagenesis_index":"diagenesis_index",
            "diagenesis/frame_common_index":"frame_common_index",
            "diagenesis/frame_bulk_index":"frame_bulk_index",
            "diagenesis/frame_shear_index":"frame_shear_index",
            "diagenesis/cementation_index":"cementation_index",
            "diagenesis/patch_saturation_index":"patch_saturation_index",
        })
    else:
        mapping.update({"mineralogy/quartz":"quartz","mineralogy/clay":"clay","mineralogy/calcite":"calcite","diagenesis/compaction_index":"compaction_index","diagenesis/cement_fraction":"cement_fraction","diagenesis/stress_index":"stress_index","fluids/gas_probability":"gas_probability"})
    for path,key in mapping.items(): h5[path][zslice]=data[key]


def generate_physical_model(config: ScenarioConfig, output_dir: Path, *, z_chunk=24, keep_temp=False):
    if h5py is None:
        raise RuntimeError("The HDF5 backend requires h5py. Install requirements.txt or use scripts/run_v8_npy.py.")
    output_dir=Path(output_dir); output_dir.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(config.seed)
    x,y,top,base,aux=_surface_geometry(config,rng)
    dz=float(config.grid["dz_m"])
    z=_regular_axis(float(np.min(top)),float(np.max(base)),dz)
    nx,ny,nz=len(x),len(y),len(z)
    name=("Buzios_3x3km" if config.scenario=="buzios" else "SEAL_5x5km")
    if int(config.grid["nx"])!=151 and config.scenario=="buzios": name+="_quick_validation"
    if int(config.grid["nx"])!=251 and config.scenario=="seal": name+="_quick_validation"
    h5_path=output_dir/f"{name}_v8.h5"
    temp_dir=output_dir/f".{name}_latents"
    if temp_dir.exists(): shutil.rmtree(temp_dir)
    lat_paths=_generate_latents(config,temp_dir,rng)
    latents={k:np.load(v,mmap_mode="r") for k,v in lat_paths.items()}

    with h5py.File(h5_path,"w") as h5:
        h5.attrs["benchmark_version"]="8.0"
        h5.attrs["scenario"]=config.scenario
        h5.attrs["display_name"]=config.display_name
        h5.attrs["seed"]=config.seed
        h5.attrs["design"]="Direct regional causal model with soft facies-conditioned property mixing; no 1-km tiling/mosaic. Rock-physics truth operator is deliberately different from DEM."
        coords=h5.require_group("coordinates")
        coords.create_dataset("x_m",data=x); coords["x_m"].attrs["units"]="m"
        coords.create_dataset("y_m",data=y); coords["y_m"].attrs["units"]="m"
        coords.create_dataset("z_tvdss_m",data=z); coords["z_tvdss_m"].attrs["units"]="m TVDSS"
        c2=(nx,ny)
        _h5_dataset(h5,"geology/top_depth_m",(nx,ny),np.float32,c2,np.nan,"m TVDSS","coordinate","Reservoir top surface.")[:] = top
        _h5_dataset(h5,"geology/base_depth_m",(nx,ny),np.float32,c2,np.nan,"m TVDSS","coordinate","Reservoir base surface.")[:] = base
        _create_volume_datasets(h5,config.scenario,(nx,ny,nz))
        for start in range(0,nz,z_chunk):
            stop=min(start+z_chunk,nz)
            zv=z[start:stop]
            tau=(zv[None,None,:]-top[...,None])/(base-top)[...,None]
            inside=(tau>=0)&(tau<=1)
            if config.scenario=="buzios": data=_buzios_chunk(x,y,zv,top,base,aux,latents,inside)
            else: data=_seal_chunk(x,y,zv,top,base,latents,inside)
            _write_chunk(h5,config.scenario,start,stop,data,inside)
            h5.flush()
        _write_common_links(h5)
        meta=h5.require_group("metadata")
        meta.attrs["facies_names_json"]=json.dumps(BUZIOS_FACIES if config.scenario=="buzios" else SEAL_FACIES)
        meta.attrs["resolved_config_json"]=json.dumps(config.raw)
    dump_resolved_config(config,output_dir/f"{name}_resolved_config.json")
    if not keep_temp: shutil.rmtree(temp_dir,ignore_errors=True)
    return h5_path
