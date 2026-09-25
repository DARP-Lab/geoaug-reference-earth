#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from geoaug_reference.validation_npy import validate_npy
p=argparse.ArgumentParser(); p.add_argument('model_root',type=Path); p.add_argument('--output',type=Path,default=None); p.add_argument('--n-traces',type=int,default=180); a=p.parse_args(); print(json.dumps(validate_npy(a.model_root,a.output,a.n_traces),indent=2,ensure_ascii=False))
