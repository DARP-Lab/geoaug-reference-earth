#!/usr/bin/env python3
"""Extract depth-domain virtual wells from a v8 HDF5 truth model."""
from __future__ import annotations
import argparse, csv
from pathlib import Path
import h5py, numpy as np
DEFAULTS=['geology/facies','geology/zone','pore_system/phi','fluids/Sw','fluids/So','fluids/Sg','rpm_inputs/Kmatrix','rpm_inputs/Gmatrix','rpm_inputs/rho_matrix','rpm_inputs/Kfluid','rpm_inputs/rho_fluid','truth/Kdry','truth/Gdry','truth/Ksat','truth/rho_sat','truth/Vp','truth/Vs']
p=argparse.ArgumentParser(); p.add_argument('h5',type=Path); p.add_argument('--x-m',type=float,required=True); p.add_argument('--y-m',type=float,required=True); p.add_argument('--datasets',nargs='*',default=DEFAULTS); p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
with h5py.File(a.h5,'r') as h5:
    x=h5['coordinates/x_m'][:]; y=h5['coordinates/y_m'][:]; z=h5['coordinates/z_tvdss_m'][:]; ix=int(np.argmin(abs(x-a.x_m))); iy=int(np.argmin(abs(y-a.y_m))); mask=h5['geology/reservoir_mask'][ix,iy,:].astype(bool)
    rows={'z_tvdss_m':z[mask]}
    for path in a.datasets: rows[path.replace('/','__')]=h5[path][ix,iy,:][mask]
cols=list(rows); n=len(rows['z_tvdss_m']); a.output.parent.mkdir(parents=True,exist_ok=True)
with a.output.open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(cols)
    for i in range(n): w.writerow([rows[c][i] for c in cols])
print(f'{a.output} (nearest x={x[ix]:.1f} m, y={y[iy]:.1f} m)')
