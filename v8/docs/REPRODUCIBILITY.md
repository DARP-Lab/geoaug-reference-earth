# Reproducibility

## Deterministic configuration

Each scenario has an explicit JSON configuration and a fixed random seed. The resolved configuration is copied beside every generated HDF5 file.

## Full-resolution model command

```bash
python scripts/run_v8_npy.py --scenario all --profile full --stage all --output outputs/full_resolution_models
```

## Quick-validation command

```bash
python scripts/run_v8_npy.py --scenario all --profile quick --stage all --output outputs/quick_validation_npy
```

Validate both scenarios and build the provenance manifest:

```bash
python scripts/validate_v8_npy.py outputs/quick_validation_npy/buzios/Buzios_3x3km_v8_quick_validation --output outputs/quick_validation_npy/buzios/validation_v8_npy.json
python scripts/validate_v8_npy.py outputs/quick_validation_npy/seal/SEAL_5x5km_v8_quick_validation --output outputs/quick_validation_npy/seal/validation_v8_npy.json
python -m unittest discover -s tests -v
python scripts/build_v8_manifest.py
```

Running the command above on a complete local package writes `outputs/V8_BUILD_MANIFEST.json`, a verifiable inventory of the source, scientific evidence and every quick-validation NPY array. The definitive distributed package has its own inventory, including arrays not committed to this smaller repository tree. Figures and summary files must come from the same run as their arrays.

## Partial reruns

```bash
python scripts/run_v8_regional.py --scenario buzios --stage physical
python scripts/run_v8_regional.py --scenario buzios --stage seismic
python scripts/run_v8_regional.py --scenario buzios --stage validate
```

## Storage strategy

HDF5 datasets are chunked and compressed with the fast LZF filter. This permits loading one trace, one section or one property without reading the complete model into memory.

## Exporting ordinary NPY volumes

```bash
python scripts/export_npy.py outputs/full_resolution_hdf5/buzios/Buzios_3x3km_v8.h5 \
  --datasets pore_system/phi truth/Vp truth/Vs truth/rho_sat \
  --output exported_npy
```


## HDF5 alternative

For a single-file representation, use `scripts/run_v8_regional.py`. The NPY backend remains the preferred full-resolution route because it avoids large-container write overhead on regional grids.
