from __future__ import annotations

import json
from pathlib import Path

import h5py
import numpy as np


def _corr(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); m=np.isfinite(a)&np.isfinite(b)
    if m.sum()<20 or np.std(a[m])<1e-12 or np.std(b[m])<1e-12: return np.nan
    return float(np.corrcoef(a[m],b[m])[0,1])


def _sample_traces(h5,n_traces=160,seed=1234):
    mask=h5["geology/reservoir_mask"]
    nx,ny,nz=mask.shape; rng=np.random.default_rng(seed)
    pairs=list(zip(rng.integers(0,nx,n_traces),rng.integers(0,ny,n_traces)))
    paths=[
        "geology/facies","pore_system/phi","pore_system/pore_compliant","pore_system/pore_reference","pore_system/pore_stiff",
        "pore_system/aspect_ratio_compliant","pore_system/aspect_ratio_reference","pore_system/aspect_ratio_stiff",
        "fluids/Sw","fluids/So","fluids/Sg","rpm_inputs/Kmatrix","rpm_inputs/Gmatrix","rpm_inputs/rho_matrix","rpm_inputs/Kfluid","rpm_inputs/rho_fluid",
        "truth/Kdry","truth/Gdry","truth/Ksat","truth/rho_sat","truth/Vp","truth/Vs",
    ]
    scenario=h5.attrs["scenario"]
    paths += (["mineralogy/calcite","mineralogy/dolomite","mineralogy/clay"] if scenario=="buzios" else ["mineralogy/quartz","mineralogy/clay","mineralogy/calcite","diagenesis/cement_fraction","fluids/gas_probability"])
    out={p:[] for p in paths}
    for ix,iy in pairs:
        valid=mask[ix,iy,:].astype(bool)
        if valid.sum()==0: continue
        for p in paths: out[p].append(h5[p][ix,iy,:][valid])
    return {p:np.concatenate(v) if v else np.array([]) for p,v in out.items()}


def validate_h5(h5_path, output_json=None, *, n_traces=160):
    h5_path=Path(h5_path); gates=[]; metrics={}
    with h5py.File(h5_path,"r") as h5:
        scenario=str(h5.attrs["scenario"])
        sample=_sample_traces(h5,n_traces=n_traces,seed=int(h5.attrs["seed"])+991)
        phi=sample["pore_system/phi"]; vp=sample["truth/Vp"]; vs=sample["truth/Vs"]; rho=sample["truth/rho_sat"]
        pc=sample["pore_system/pore_compliant"]; pr=sample["pore_system/pore_reference"]; ps=sample["pore_system/pore_stiff"]
        ac=sample["pore_system/aspect_ratio_compliant"]; ar=sample["pore_system/aspect_ratio_reference"]; ast=sample["pore_system/aspect_ratio_stiff"]
        sw=sample["fluids/Sw"]; so=sample["fluids/So"]; sg=sample["fluids/Sg"]
        fac=sample["geology/facies"].astype(int)
        if scenario=="buzios": minerals=np.stack([sample["mineralogy/calcite"],sample["mineralogy/dolomite"],sample["mineralogy/clay"]],axis=-1)
        else: minerals=np.stack([sample["mineralogy/quartz"],sample["mineralogy/clay"],sample["mineralogy/calcite"]],axis=-1)
        metrics["sample_count"]=int(phi.size)
        metrics["mineral_closure_max_abs_error"]=float(np.max(np.abs(minerals.sum(axis=-1)-1)))
        metrics["fluid_closure_max_abs_error"]=float(np.max(np.abs(sw+so+sg-1)))
        metrics["pore_closure_max_abs_error"]=float(np.max(np.abs(pc+pr+ps-1)))
        metrics["aspect_ratio_order_fraction"]=float(np.mean((ac<ar)&(ar<ast)))
        metrics["vp_min_m_s"]=float(np.min(vp)); metrics["vp_max_m_s"]=float(np.max(vp)); metrics["vs_min_m_s"]=float(np.min(vs)); metrics["rho_min_kg_m3"]=float(np.min(rho)); metrics["rho_max_kg_m3"]=float(np.max(rho))
        rho_calc=(1-phi)*sample["rpm_inputs/rho_matrix"]+phi*sample["rpm_inputs/rho_fluid"]
        metrics["density_mass_balance_max_abs_kg_m3"]=float(np.max(np.abs(rho_calc-rho)))
        vp_calc=np.sqrt((sample["truth/Ksat"]+4*sample["truth/Gdry"]/3)/rho)
        vs_calc=np.sqrt(sample["truth/Gdry"]/rho)
        metrics["vp_reconstruction_max_abs_m_s"]=float(np.max(np.abs(vp_calc-vp)))
        metrics["vs_reconstruction_max_abs_m_s"]=float(np.max(np.abs(vs_calc-vs)))
        fac_corr_phi_vp=[]; fac_corr_phi_rho=[]
        for f in np.unique(fac):
            m=fac==f
            if m.sum()>200:
                fac_corr_phi_vp.append(_corr(phi[m],vp[m])); fac_corr_phi_rho.append(_corr(phi[m],rho[m]))
        metrics["median_within_facies_corr_phi_vp"]=float(np.nanmedian(fac_corr_phi_vp))
        metrics["median_within_facies_corr_phi_rho"]=float(np.nanmedian(fac_corr_phi_rho))
        if scenario=="buzios":
            metrics["corr_dolomite_rho_matrix"]=_corr(sample["mineralogy/dolomite"],sample["rpm_inputs/rho_matrix"])
        else:
            metrics["corr_cement_Kdry"]=_corr(sample["diagenesis/cement_fraction"],sample["truth/Kdry"])
            metrics["corr_Sg_Kfluid"]=_corr(sg,sample["rpm_inputs/Kfluid"])
        # Geometry/no-repeat diagnostic using top surface at nominal 1-km shifts.
        top=h5["geology/top_depth_m"][:]; dx=float(np.median(np.diff(h5["coordinates/x_m"][:])))
        shift=int(round(1000.0/dx))
        if top.shape[0]>shift and top.shape[1]>shift:
            metrics["top_surface_corr_shift_1km_x"]=_corr(top[:-shift,:].ravel(),top[shift:,:].ravel())
            metrics["top_surface_exact_repeat_max_abs_m"]=float(np.max(np.abs(top[:-shift,:]-top[shift:,:])))
        # Gates
        def gate(name,condition,value): gates.append({"name":name,"pass":bool(condition),"value":value})
        gate("mineral_closure",metrics["mineral_closure_max_abs_error"]<2e-5,metrics["mineral_closure_max_abs_error"])
        gate("fluid_closure",metrics["fluid_closure_max_abs_error"]<2e-5,metrics["fluid_closure_max_abs_error"])
        gate("pore_closure",metrics["pore_closure_max_abs_error"]<2e-5,metrics["pore_closure_max_abs_error"])
        gate("aspect_ratio_order",metrics["aspect_ratio_order_fraction"]>0.999,metrics["aspect_ratio_order_fraction"])
        gate("velocity_physical",metrics["vp_min_m_s"]>1200 and metrics["vs_min_m_s"]>500 and metrics["vp_max_m_s"]<8500,[metrics["vp_min_m_s"],metrics["vp_max_m_s"],metrics["vs_min_m_s"]])
        gate("density_physical",1600<metrics["rho_min_kg_m3"]<3100 and metrics["rho_max_kg_m3"]<3200,[metrics["rho_min_kg_m3"],metrics["rho_max_kg_m3"]])
        gate("mass_balance",metrics["density_mass_balance_max_abs_kg_m3"]<2e-3,metrics["density_mass_balance_max_abs_kg_m3"])
        gate("elastic_reconstruction",metrics["vp_reconstruction_max_abs_m_s"]<2e-3 and metrics["vs_reconstruction_max_abs_m_s"]<2e-3,[metrics["vp_reconstruction_max_abs_m_s"],metrics["vs_reconstruction_max_abs_m_s"]])
        gate("conditional_phi_vp",metrics["median_within_facies_corr_phi_vp"]<-0.10,metrics["median_within_facies_corr_phi_vp"])
        gate("conditional_phi_rho",metrics["median_within_facies_corr_phi_rho"]<-0.10,metrics["median_within_facies_corr_phi_rho"])
        if scenario=="buzios": gate("dolomite_heavier_matrix",metrics["corr_dolomite_rho_matrix"]>0.15,metrics["corr_dolomite_rho_matrix"])
        else:
            gate("cement_stiffening",metrics["corr_cement_Kdry"]>0.10,metrics["corr_cement_Kdry"])
            gate("gas_softens_fluid",metrics["corr_Sg_Kfluid"]<-0.20,metrics["corr_Sg_Kfluid"])
        if "seismic" in h5:
            expected={"PS01","PS02","PS03","PS04","PS05","FULL"}; present=set(h5["seismic/time"].keys())
            metrics["seismic_stacks_present"]=sorted(expected & present); gate("seismic_products",expected.issubset(present),sorted(present))
    status="PASS" if all(g["pass"] for g in gates) else "FAIL"
    report={"file":str(h5_path),"status":status,"metrics":metrics,"gates":gates}
    if output_json: Path(output_json).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report
