from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
from numpy.lib.format import open_memmap

from .config import ScenarioConfig, dump_resolved_config
from .constants import BUZIOS_FACIES, SEAL_FACIES
from .generator import _surface_geometry, _generate_latents, _buzios_chunk, _seal_chunk, _regular_axis
from .seismic import absolute_top_twt, bands_from_config, forward_stacks_block


FLOAT_PATHS_COMMON = [
    'geology/facies_confidence','geology/facies_entropy',
    'pore_system/phi','pore_system/pore_compliant','pore_system/pore_reference','pore_system/pore_stiff',
    'pore_system/aspect_ratio_compliant','pore_system/aspect_ratio_reference','pore_system/aspect_ratio_stiff','pore_system/critical_phi',
    'fluids/Sw','fluids/So','fluids/Sg',
    'rpm_inputs/Kmatrix','rpm_inputs/Gmatrix','rpm_inputs/rho_matrix','rpm_inputs/Kfluid','rpm_inputs/rho_fluid',
    'truth/Kdry','truth/Gdry','truth/Ksat','truth/rho_sat','truth/Vp','truth/Vs','truth/Ip','truth/Is','truth/VpVs'
]


def _array_file(root: Path, logical_path: str) -> Path:
    p=root/(logical_path+'.npy'); p.parent.mkdir(parents=True,exist_ok=True); return p


def _open_outputs(root: Path, scenario: str, shape3):
    outputs={}
    for path in ['geology/reservoir_mask','geology/facies','geology/zone','geology/depositional_element']:
        dtype=np.uint8 if path.endswith('reservoir_mask') else np.int16
        outputs[path]=open_memmap(_array_file(root,path),mode='w+',dtype=dtype,shape=shape3)
    for path in FLOAT_PATHS_COMMON:
        outputs[path]=open_memmap(_array_file(root,path),mode='w+',dtype=np.float32,shape=shape3)
    extras=(
        ['mineralogy/calcite','mineralogy/dolomite','mineralogy/clay','diagenesis/diagenesis_index','diagenesis/frame_common_index','diagenesis/frame_bulk_index','diagenesis/frame_shear_index','diagenesis/cementation_index','diagenesis/patch_saturation_index']
        if scenario=='buzios' else
        ['mineralogy/quartz','mineralogy/clay','mineralogy/calcite','diagenesis/compaction_index','diagenesis/cement_fraction','diagenesis/stress_index','fluids/gas_probability']
    )
    for path in extras: outputs[path]=open_memmap(_array_file(root,path),mode='w+',dtype=np.float32,shape=shape3)
    return outputs


def _write_npy_chunk(outputs, scenario, start, stop, data, inside):
    sl=np.s_[:,:,start:stop]
    outputs['geology/reservoir_mask'][sl]=inside.astype(np.uint8)
    outputs['geology/facies'][sl]=data['facies']; outputs['geology/zone'][sl]=data['zone']; outputs['geology/depositional_element'][sl]=data['depositional_element']
    mapping={
        'geology/facies_confidence':'facies_confidence','geology/facies_entropy':'facies_entropy',
        'pore_system/phi':'phi','pore_system/pore_compliant':'pore_compliant','pore_system/pore_reference':'pore_reference','pore_system/pore_stiff':'pore_stiff',
        'pore_system/aspect_ratio_compliant':'aspect_ratio_compliant','pore_system/aspect_ratio_reference':'aspect_ratio_reference','pore_system/aspect_ratio_stiff':'aspect_ratio_stiff','pore_system/critical_phi':'critical_phi',
        'fluids/Sw':'Sw','fluids/So':'So','fluids/Sg':'Sg','rpm_inputs/Kmatrix':'Kmatrix','rpm_inputs/Gmatrix':'Gmatrix','rpm_inputs/rho_matrix':'rho_matrix','rpm_inputs/Kfluid':'Kfluid','rpm_inputs/rho_fluid':'rho_fluid',
        'truth/Kdry':'Kdry','truth/Gdry':'Gdry','truth/Ksat':'Ksat','truth/rho_sat':'rho_sat','truth/Vp':'Vp','truth/Vs':'Vs','truth/Ip':'Ip','truth/Is':'Is','truth/VpVs':'VpVs'
    }
    if scenario=='buzios': mapping.update({'mineralogy/calcite':'calcite','mineralogy/dolomite':'dolomite','mineralogy/clay':'clay','diagenesis/diagenesis_index':'diagenesis_index','diagenesis/frame_common_index':'frame_common_index','diagenesis/frame_bulk_index':'frame_bulk_index','diagenesis/frame_shear_index':'frame_shear_index','diagenesis/cementation_index':'cementation_index','diagenesis/patch_saturation_index':'patch_saturation_index'})
    else: mapping.update({'mineralogy/quartz':'quartz','mineralogy/clay':'clay','mineralogy/calcite':'calcite','diagenesis/compaction_index':'compaction_index','diagenesis/cement_fraction':'cement_fraction','diagenesis/stress_index':'stress_index','fluids/gas_probability':'gas_probability'})
    for path,key in mapping.items(): outputs[path][sl]=data[key]


def generate_physical_npy(config: ScenarioConfig, output_dir: Path, *, z_chunk=24, keep_temp=False):
    output_dir=Path(output_dir); model_root=output_dir/('Buzios_3x3km_v8' if config.scenario=='buzios' else 'SEAL_5x5km_v8')
    if int(config.grid['nx']) not in (151,251): model_root=output_dir/(model_root.name+'_quick_validation')
    if model_root.exists(): shutil.rmtree(model_root)
    model_root.mkdir(parents=True)
    rng=np.random.default_rng(config.seed); x,y,top,base,aux=_surface_geometry(config,rng); dz=float(config.grid['dz_m']); z=_regular_axis(float(np.min(top)),float(np.max(base)),dz); nx,ny,nz=len(x),len(y),len(z)
    for path,data in [('coordinates/x_m',x),('coordinates/y_m',y),('coordinates/z_tvdss_m',z),('geology/top_depth_m',top),('geology/base_depth_m',base)]:
        p=_array_file(model_root,path); np.save(p,data,allow_pickle=False)
    temp=model_root/'.latents'; lat_paths=_generate_latents(config,temp,rng); latents={k:np.load(v,mmap_mode='r') for k,v in lat_paths.items()}
    outputs=_open_outputs(model_root,config.scenario,(nx,ny,nz))
    for start in range(0,nz,z_chunk):
        stop=min(start+z_chunk,nz); zv=z[start:stop]; tau=(zv[None,None,:]-top[...,None])/(base-top)[...,None]; inside=(tau>=0)&(tau<=1)
        data=_buzios_chunk(x,y,zv,top,base,aux,latents,inside) if config.scenario=='buzios' else _seal_chunk(x,y,zv,top,base,latents,inside)
        _write_npy_chunk(outputs,config.scenario,start,stop,data,inside)
    for mm in outputs.values(): mm.flush()
    del outputs
    meta={'benchmark_version':'8.0','scenario':config.scenario,'display_name':config.display_name,'seed':config.seed,'shape':[nx,ny,nz],'grid':config.grid,'design':'direct regional causal model with soft facies-conditioned property mixing; no 1-km tiling/mosaic','facies_names':BUZIOS_FACIES if config.scenario=='buzios' else SEAL_FACIES,'storage':'one NumPy NPY file per variable; array order [x,y,z]'}
    (model_root/'metadata').mkdir(exist_ok=True); (model_root/'metadata/model.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); dump_resolved_config(config,model_root/'metadata/resolved_config.json')
    if not keep_temp: shutil.rmtree(temp,ignore_errors=True)
    return model_root


def _load(root,path,mmap='r'): return np.load(_array_file(root,path),mmap_mode=mmap,allow_pickle=False)


def create_twt_mapping_npy(model_root: Path, config: ScenarioConfig, *, xy_block=16):
    root=Path(model_root); x=_load(root,'coordinates/x_m',None); y=_load(root,'coordinates/y_m',None); z=_load(root,'coordinates/z_tvdss_m',None); nx,ny,nz=len(x),len(y),len(z); dz=float(config.grid['dz_m'])
    top=_load(root,'geology/top_depth_m',None); top_twt=absolute_top_twt(top,config.overburden).astype(np.float32); np.save(_array_file(root,'mapping/top_twt_s'),top_twt,allow_pickle=False)
    twt=open_memmap(_array_file(root,'mapping/twt_s'),mode='w+',dtype=np.float32,shape=(nx,ny,nz)); base_twt=np.full((nx,ny),np.nan,dtype=np.float32); vp=_load(root,'truth/Vp'); mask=_load(root,'geology/reservoir_mask')
    for ix0 in range(0,nx,xy_block):
        ix1=min(ix0+xy_block,nx)
        for iy0 in range(0,ny,xy_block):
            iy1=min(iy0+xy_block,ny); vb=vp[ix0:ix1,iy0:iy1,:]; mb=mask[ix0:ix1,iy0:iy1,:].astype(bool); out=np.full(vb.shape,np.nan,dtype=np.float32)
            for i in range(vb.shape[0]):
                for j in range(vb.shape[1]):
                    idx=np.flatnonzero(mb[i,j]);
                    if idx.size<2: continue
                    i0,i1=idx[0],idx[-1]; v=vb[i,j,i0:i1+1].astype(float); t=np.empty(len(v),float); t[0]=float(top_twt[ix0+i,iy0+j]); t[1:]=t[0]+np.cumsum(dz*(1/v[:-1]+1/v[1:])); out[i,j,i0:i1+1]=t.astype(np.float32); base_twt[ix0+i,iy0+j]=t[-1]
            twt[ix0:ix1,iy0:iy1,:]=out
    twt.flush(); np.save(_array_file(root,'mapping/base_twt_s'),base_twt,allow_pickle=False); return float(np.nanmin(top_twt)),float(np.nanmax(base_twt))


def generate_seismic_npy(model_root: Path, config: ScenarioConfig, *, xy_block=16):
    root=Path(model_root); tmin,tmax=create_twt_mapping_npy(root,config,xy_block=xy_block); sc=config.seismic; dt=float(sc['dt_s']); start=np.floor(tmin/dt)*dt; stop=np.ceil(tmax/dt)*dt; nt=int(round((stop-start)/dt))+1; time=start+dt*np.arange(nt,dtype=np.float64); np.save(_array_file(root,'seismic/time/twt_s'),time,allow_pickle=False)
    x=_load(root,'coordinates/x_m',None); y=_load(root,'coordinates/y_m',None); z=_load(root,'coordinates/z_tvdss_m',None); nx,ny,nz=len(x),len(y),len(z); bands=bands_from_config(sc)
    time_out={}; depth_out={}
    for b in bands:
        time_out[b.name]=open_memmap(_array_file(root,f'seismic/time/{b.name}'),mode='w+',dtype=np.float32,shape=(nx,ny,nt)); time_out[b.name+'_clean']=open_memmap(_array_file(root,f'seismic/time/{b.name}_clean'),mode='w+',dtype=np.float32,shape=(nx,ny,nt)); depth_out[b.name]=open_memmap(_array_file(root,f'seismic/depth_aligned/{b.name}'),mode='w+',dtype=np.float32,shape=(nx,ny,nz))
    twtd=_load(root,'mapping/twt_s'); mask=_load(root,'geology/reservoir_mask'); elastic_src=[_load(root,p) for p in ('truth/Vp','truth/Vs','truth/rho_sat')]; block_index=0
    for ix0 in range(0,nx,xy_block):
        ix1=min(ix0+xy_block,nx)
        for iy0 in range(0,ny,xy_block):
            iy1=min(iy0+xy_block,ny); tb=twtd[ix0:ix1,iy0:iy1,:]; mb=mask[ix0:ix1,iy0:iy1,:].astype(bool); elastic=[]
            for src in elastic_src:
                sb=src[ix0:ix1,iy0:iy1,:]; out=np.empty((ix1-ix0,iy1-iy0,nt),dtype=np.float32)
                for i in range(out.shape[0]):
                    for j in range(out.shape[1]):
                        idx=np.flatnonzero(mb[i,j]&np.isfinite(tb[i,j])); vals=sb[i,j,idx]; tt=tb[i,j,idx]; out[i,j]=np.interp(time,tt,vals,left=vals[0],right=vals[-1]).astype(np.float32)
                elastic.append(out)
            rng=np.random.default_rng(config.seed+900000+block_index); noisy,clean,diag=forward_stacks_block(*elastic,bands,dt_s=dt,phase_rotation_deg=float(sc['phase_rotation_deg']),angle_increment_deg=float(sc['angle_increment_deg']),tukey_alpha=float(sc['tukey_alpha']),noise_fraction=float(sc['noise_fraction']),rng=rng,wavelet_duration_s=float(sc['wavelet_duration_s']))
            for k,b in enumerate(bands):
                time_out[b.name][ix0:ix1,iy0:iy1,:]=noisy[...,k]; time_out[b.name+'_clean'][ix0:ix1,iy0:iy1,:]=clean[...,k]; aligned=np.full((ix1-ix0,iy1-iy0,nz),np.nan,dtype=np.float32)
                for i in range(aligned.shape[0]):
                    for j in range(aligned.shape[1]):
                        valid=mb[i,j]&np.isfinite(tb[i,j]); aligned[i,j,valid]=np.interp(tb[i,j,valid],time,noisy[i,j,:,k]).astype(np.float32)
                depth_out[b.name][ix0:ix1,iy0:iy1,:]=aligned
            block_index+=1
    for mm in list(time_out.values())+list(depth_out.values()): mm.flush()
    seismic_meta={'bands':[{'name':b.name,'angle_min_deg':b.angle_min_deg,'angle_max_deg':b.angle_max_deg,'frequency_hz':b.frequency_hz} for b in bands],'dt_s':dt,'color_convention':'seismic blue-white-red, symmetric about zero','full_stack_note':'FULL is forward modelled directly over 0-40 degrees; not an arithmetic average of partial stacks.'}
    (root/'metadata/seismic.json').write_text(json.dumps(seismic_meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return root
