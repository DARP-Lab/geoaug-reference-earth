#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from geoaug_reference.validation import validate_h5
p=argparse.ArgumentParser(); p.add_argument('h5',type=Path); p.add_argument('--output',type=Path,default=None); p.add_argument('--n-traces',type=int,default=180)
a=p.parse_args(); report=validate_h5(a.h5,a.output,n_traces=a.n_traces); print(json.dumps(report,indent=2,ensure_ascii=False))
