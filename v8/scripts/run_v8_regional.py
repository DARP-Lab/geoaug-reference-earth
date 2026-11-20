#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))

from geoaug_v8.config import load_config
from geoaug_v8.generator import generate_physical_model
from geoaug_v8.seismic import generate_seismic
from geoaug_v8.validation import validate_h5


def default_config(scenario):
    return ROOT/'configs'/('buzios_3x3km.json' if scenario=='buzios' else 'seal_5x5km.json')


def main():
    p=argparse.ArgumentParser(description='Generate GeoAug Benchmark v8 direct regional models.')
    p.add_argument('--scenario',choices=('buzios','seal','all'),default='all')
    p.add_argument('--profile',choices=('full','quick','smoke'),default='full')
    p.add_argument('--stage',choices=('physical','seismic','validate','all'),default='all')
    p.add_argument('--output',type=Path,default=ROOT/'outputs'/'full_resolution_hdf5')
    p.add_argument('--xy-block',type=int,default=16)
    p.add_argument('--z-chunk',type=int,default=24)
    p.add_argument('--keep-temp',action='store_true')
    args=p.parse_args()
    scenarios=('buzios','seal') if args.scenario=='all' else (args.scenario,)
    summaries=[]
    for scenario in scenarios:
        cfg=load_config(default_config(scenario),profile=args.profile)
        scenario_out=args.output/scenario
        scenario_out.mkdir(parents=True,exist_ok=True)
        expected=('Buzios_3x3km' if scenario=='buzios' else 'SEAL_5x5km') + ('_quick_validation' if args.profile in ('quick','smoke') else '') + '_v8.h5'
        h5_path=scenario_out/expected
        if args.stage in ('physical','all'):
            h5_path=generate_physical_model(cfg,scenario_out,z_chunk=args.z_chunk,keep_temp=args.keep_temp)
        if not h5_path.exists():
            raise FileNotFoundError(f'{h5_path} does not exist; run --stage physical or all first')
        if args.stage in ('seismic','all'):
            generate_seismic(h5_path,cfg,xy_block=args.xy_block)
        if args.stage in ('validate','all'):
            report=validate_h5(h5_path,scenario_out/'validation_v8.json',n_traces=80 if args.profile in ('quick','smoke') else 180)
            summaries.append({'scenario':scenario,'file':str(h5_path),'validation':report['status']})
        else:
            summaries.append({'scenario':scenario,'file':str(h5_path)})
    print(json.dumps(summaries,indent=2,ensure_ascii=False))

if __name__=='__main__': main()
