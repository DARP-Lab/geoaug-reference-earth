"""Minimal example: load a single virtual well of DEM-ready v8 inputs."""
from pathlib import Path
import h5py
import numpy as np

MODEL=Path('outputs/full_resolution_hdf5/buzios/Buzios_3x3km_v8.h5')
X_M,Y_M=1500.0,1500.0

with h5py.File(MODEL,'r') as h5:
    x=h5['coordinates/x_m'][:]; y=h5['coordinates/y_m'][:]; z=h5['coordinates/z_tvdss_m'][:]
    ix=int(np.argmin(abs(x-X_M))); iy=int(np.argmin(abs(y-Y_M)))
    valid=h5['geology/reservoir_mask'][ix,iy,:].astype(bool)
    inputs={
        'z_m':z[valid],
        'phi':h5['rpm_inputs/phi'][ix,iy,:][valid],
        'Kmatrix':h5['rpm_inputs/Kmatrix'][ix,iy,:][valid],
        'Gmatrix':h5['rpm_inputs/Gmatrix'][ix,iy,:][valid],
        'rho_matrix':h5['rpm_inputs/rho_matrix'][ix,iy,:][valid],
        'Kfluid':h5['rpm_inputs/Kfluid'][ix,iy,:][valid],
        'rho_fluid':h5['rpm_inputs/rho_fluid'][ix,iy,:][valid],
        'pore_fractions':np.stack([
            h5['rpm_inputs/pore_compliant'][ix,iy,:][valid],
            h5['rpm_inputs/pore_reference'][ix,iy,:][valid],
            h5['rpm_inputs/pore_stiff'][ix,iy,:][valid]],axis=-1),
        'aspect_ratios':np.stack([
            h5['rpm_inputs/aspect_ratio_compliant'][ix,iy,:][valid],
            h5['rpm_inputs/aspect_ratio_reference'][ix,iy,:][valid],
            h5['rpm_inputs/aspect_ratio_stiff'][ix,iy,:][valid]],axis=-1),
    }
    # Read truth only after the candidate forward model has been evaluated.
    truth_vp=h5['truth/Vp'][ix,iy,:][valid]
print('Loaded',len(inputs['z_m']),'depth samples; truth Vp is reserved for scoring.')
