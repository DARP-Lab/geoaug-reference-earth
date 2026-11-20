#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from geoaug_v8.config import load_config
from geoaug_v8.npy_backend import generate_physical_npy, generate_seismic_npy

def cfg_path(s): return ROOT/'configs'/('buzios_3x3km.json' if s=='buzios' else 'seal_5x5km.json')
p=argparse.ArgumentParser(); p.add_argument('--scenario',choices=('buzios','seal','all'),default='all'); p.add_argument('--profile',choices=('full','quick','smoke'),default='full'); p.add_argument('--stage',choices=('physical','seismic','all'),default='all'); p.add_argument('--output',type=Path,default=ROOT/'outputs'/'full_resolution_models'); p.add_argument('--z-chunk',type=int,default=24); p.add_argument('--xy-block',type=int,default=16)
a=p.parse_args(); scenarios=('buzios','seal') if a.scenario=='all' else (a.scenario,); results=[]
for s in scenarios:
    cfg=load_config(cfg_path(s),a.profile); out=a.output/s; name=('Buzios_3x3km_v8' if s=='buzios' else 'SEAL_5x5km_v8')+('_quick_validation' if a.profile in ('quick','smoke') else ''); root=out/name
    if a.stage in ('physical','all'): root=generate_physical_npy(cfg,out,z_chunk=a.z_chunk)
    if a.stage in ('seismic','all'): generate_seismic_npy(root,cfg,xy_block=a.xy_block)
    results.append({'scenario':s,'model_root':str(root)})
print(json.dumps(results,indent=2))
