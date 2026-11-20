#!/usr/bin/env python3
"""Export selected HDF5 datasets to ordinary NumPy NPY files."""
from __future__ import annotations
import argparse
from pathlib import Path
import h5py, numpy as np
p=argparse.ArgumentParser(); p.add_argument('h5',type=Path); p.add_argument('--datasets',nargs='+',required=True); p.add_argument('--output',type=Path,required=True)
a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
with h5py.File(a.h5,'r') as h5:
    for path in a.datasets:
        key=path.strip('/'); arr=h5[key][:]; name=key.replace('/','__')+'.npy'; np.save(a.output/name,arr,allow_pickle=False); print(a.output/name)
