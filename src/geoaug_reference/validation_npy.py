from __future__ import annotations
import json
from pathlib import Path
import numpy as np


def _load(root,path): return np.load(Path(root)/(path+'.npy'),mmap_mode='r',allow_pickle=False)
def _corr(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); m=np.isfinite(a)&np.isfinite(b)
    if m.sum()<20 or np.std(a[m])<1e-12 or np.std(b[m])<1e-12: return np.nan
    return float(np.corrcoef(a[m],b[m])[0,1])

def _sample(root,n_traces,seed):
    mask=_load(root,'geology/reservoir_mask'); nx,ny,nz=mask.shape; rng=np.random.default_rng(seed)
    common=['geology/facies','pore_system/phi','pore_system/pore_compliant','pore_system/pore_reference','pore_system/pore_stiff','pore_system/aspect_ratio_compliant','pore_system/aspect_ratio_reference','pore_system/aspect_ratio_stiff','fluids/Sw','fluids/So','fluids/Sg','rpm_inputs/Kmatrix','rpm_inputs/Gmatrix','rpm_inputs/rho_matrix','rpm_inputs/Kfluid','rpm_inputs/rho_fluid','truth/Kdry','truth/Gdry','truth/Ksat','truth/rho_sat','truth/Vp','truth/Vs']
    meta=json.loads((Path(root)/'metadata/model.json').read_text()); scenario=meta['scenario']
    common += ['mineralogy/calcite','mineralogy/dolomite','mineralogy/clay'] if scenario=='buzios' else ['mineralogy/quartz','mineralogy/clay','mineralogy/calcite','diagenesis/cement_fraction','fluids/gas_probability']
    arrays={p:_load(root,p) for p in common}; out={p:[] for p in common}
    for _ in range(n_traces):
        ix=int(rng.integers(0,nx)); iy=int(rng.integers(0,ny)); valid=mask[ix,iy,:].astype(bool)
        if not valid.any(): continue
        for p,a in arrays.items(): out[p].append(a[ix,iy,:][valid])
    return scenario,{p:np.concatenate(v) for p,v in out.items() if v}

def validate_npy(root,output_json=None,n_traces=180):
    root=Path(root); meta=json.loads((root/'metadata/model.json').read_text()); scenario,s=_sample(root,n_traces,int(meta['seed'])+991)
    phi=s['pore_system/phi']; vp=s['truth/Vp']; vs=s['truth/Vs']; rho=s['truth/rho_sat']; fac=s['geology/facies'].astype(int)
    pc,pr,ps=s['pore_system/pore_compliant'],s['pore_system/pore_reference'],s['pore_system/pore_stiff']; ac,ar,ast=s['pore_system/aspect_ratio_compliant'],s['pore_system/aspect_ratio_reference'],s['pore_system/aspect_ratio_stiff']; sw,so,sg=s['fluids/Sw'],s['fluids/So'],s['fluids/Sg']
    minerals=np.stack([s['mineralogy/calcite'],s['mineralogy/dolomite'],s['mineralogy/clay']],axis=-1) if scenario=='buzios' else np.stack([s['mineralogy/quartz'],s['mineralogy/clay'],s['mineralogy/calcite']],axis=-1)
    metrics={'sample_count':int(phi.size),'mineral_closure_max_abs_error':float(np.max(np.abs(minerals.sum(-1)-1))),'fluid_closure_max_abs_error':float(np.max(np.abs(sw+so+sg-1))),'pore_closure_max_abs_error':float(np.max(np.abs(pc+pr+ps-1))),'aspect_ratio_order_fraction':float(np.mean((ac<ar)&(ar<ast))),'vp_min_m_s':float(vp.min()),'vp_max_m_s':float(vp.max()),'vs_min_m_s':float(vs.min()),'rho_min_kg_m3':float(rho.min()),'rho_max_kg_m3':float(rho.max())}
    rho_calc=(1-phi)*s['rpm_inputs/rho_matrix']+phi*s['rpm_inputs/rho_fluid']; metrics['density_mass_balance_max_abs_kg_m3']=float(np.max(np.abs(rho_calc-rho)))
    vp_calc=np.sqrt((s['truth/Ksat']+4*s['truth/Gdry']/3)/rho); vs_calc=np.sqrt(s['truth/Gdry']/rho); metrics['vp_reconstruction_max_abs_m_s']=float(np.max(np.abs(vp_calc-vp))); metrics['vs_reconstruction_max_abs_m_s']=float(np.max(np.abs(vs_calc-vs)))
    cv=[]; cr=[]
    for f in np.unique(fac):
        m=fac==f
        if m.sum()>200: cv.append(_corr(phi[m],vp[m])); cr.append(_corr(phi[m],rho[m]))
    metrics['median_within_facies_corr_phi_vp']=float(np.nanmedian(cv)); metrics['median_within_facies_corr_phi_rho']=float(np.nanmedian(cr))
    if scenario=='buzios': metrics['corr_dolomite_rho_matrix']=_corr(s['mineralogy/dolomite'],s['rpm_inputs/rho_matrix'])
    else: metrics['corr_cement_Kdry']=_corr(s['diagenesis/cement_fraction'],s['truth/Kdry']); metrics['corr_Sg_Kfluid']=_corr(sg,s['rpm_inputs/Kfluid'])
    gates=[]
    def gate(name,c,v): gates.append({'name':name,'pass':bool(c),'value':v})
    gate('mineral_closure',metrics['mineral_closure_max_abs_error']<2e-5,metrics['mineral_closure_max_abs_error']); gate('fluid_closure',metrics['fluid_closure_max_abs_error']<2e-5,metrics['fluid_closure_max_abs_error']); gate('pore_closure',metrics['pore_closure_max_abs_error']<2e-5,metrics['pore_closure_max_abs_error']); gate('aspect_ratio_order',metrics['aspect_ratio_order_fraction']>0.999,metrics['aspect_ratio_order_fraction']); gate('conditional_phi_vp',metrics['median_within_facies_corr_phi_vp']<-0.10,metrics['median_within_facies_corr_phi_vp']); gate('conditional_phi_rho',metrics['median_within_facies_corr_phi_rho']<-0.10,metrics['median_within_facies_corr_phi_rho']); gate('mass_balance',metrics['density_mass_balance_max_abs_kg_m3']<2e-3,metrics['density_mass_balance_max_abs_kg_m3']); gate('elastic_reconstruction',metrics['vp_reconstruction_max_abs_m_s']<2e-3 and metrics['vs_reconstruction_max_abs_m_s']<2e-3,[metrics['vp_reconstruction_max_abs_m_s'],metrics['vs_reconstruction_max_abs_m_s']])
    if scenario=='buzios': gate('dolomite_heavier_matrix',metrics['corr_dolomite_rho_matrix']>0.15,metrics['corr_dolomite_rho_matrix'])
    else: gate('cement_stiffening',metrics['corr_cement_Kdry']>0.10,metrics['corr_cement_Kdry']); gate('gas_softens_fluid',metrics['corr_Sg_Kfluid']<-0.20,metrics['corr_Sg_Kfluid'])
    if (root/'seismic/time/FULL.npy').exists(): gate('seismic_products',all((root/f'seismic/time/{name}.npy').exists() for name in ['PS01','PS02','PS03','PS04','PS05','FULL']),True)
    report={'model_root':str(root),'status':'PASS' if all(g['pass'] for g in gates) else 'FAIL','metrics':metrics,'gates':gates}
    if output_json: Path(output_json).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return report
