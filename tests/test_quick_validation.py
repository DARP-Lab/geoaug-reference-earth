from pathlib import Path
import sys
import h5py
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from geoaug_reference.config import load_config
from geoaug_reference.generator import generate_physical_model
from geoaug_reference.validation import validate_h5


def test_buzios_physical_quick_validation(tmp_path):
    cfg=load_config(ROOT/'configs'/'buzios_3x3km.json','quick')
    path=generate_physical_model(cfg,tmp_path,z_chunk=16)
    report=validate_h5(path,n_traces=30)
    assert report['status']=='PASS', report
    with h5py.File(path,'r') as h5:
        valid=h5['geology/reservoir_mask'][:].astype(bool)
        closure=h5['fluids/Sw'][:]+h5['fluids/So'][:]+h5['fluids/Sg'][:]
        assert np.nanmax(np.abs(closure[valid]-1))<1e-5

from geoaug_reference.npy_backend import generate_physical_npy
from geoaug_reference.validation_npy import validate_npy

def test_seal_npy_physical_quick_validation(tmp_path):
    cfg=load_config(ROOT/'configs'/'seal_5x5km.json','quick')
    root=generate_physical_npy(cfg,tmp_path,z_chunk=16)
    report=validate_npy(root,n_traces=30)
    assert report['status']=='PASS', report
