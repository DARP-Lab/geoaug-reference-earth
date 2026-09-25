# Reproducibility

## Deterministic configuration

Each scenario has an explicit JSON configuration and a fixed random seed. The resolved configuration is copied beside every generated HDF5 file.

## Full-resolution model command

```bash
python scripts/generate_models.py --scenario all --profile full --stage all --output outputs/full_resolution_models
```

## Quick-validation command

```bash
python scripts/generate_models.py --scenario all --profile quick --stage all --output outputs/quick_validation_npy
```

## Partial reruns

```bash
python scripts/generate_models_hdf5.py --scenario buzios --stage physical
python scripts/generate_models_hdf5.py --scenario buzios --stage seismic
python scripts/generate_models_hdf5.py --scenario buzios --stage validate
```

## Storage strategy

HDF5 datasets are chunked and compressed with the fast LZF filter. This permits loading one trace, one section or one property without reading the complete model into memory.

## Exporting ordinary NPY volumes

```bash
python scripts/export_npy.py outputs/full_resolution_hdf5/buzios/Buzios_3x3km.h5 \
  --datasets pore_system/phi truth/Vp truth/Vs truth/rho_sat \
  --output exported_npy
```


## HDF5 alternative

For a single-file representation, use `scripts/generate_models_hdf5.py`. The NPY backend remains the preferred full-resolution route because it avoids large-container write overhead on regional grids.
