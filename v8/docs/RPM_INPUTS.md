# Guide for users: rock-physics inputs in v8

## Recommended model inputs

For DEM or another pore-geometry rock-physics model, use:

### Geometry / conditioning

- `/geology/facies`
- `/geology/zone`
- `/geology/depositional_element`
- `/pore_system/phi`

### Pore families

- `/pore_system/pore_compliant`
- `/pore_system/pore_reference`
- `/pore_system/pore_stiff`
- `/pore_system/aspect_ratio_compliant`
- `/pore_system/aspect_ratio_reference`
- `/pore_system/aspect_ratio_stiff`

The three pore-family fractions close to one. The aspect-ratio fields are spatially varying and facies/diagenesis dependent.

### Matrix

- `/rpm_inputs/Kmatrix`
- `/rpm_inputs/Gmatrix`
- `/rpm_inputs/rho_matrix`

The mineralogical end members are also available explicitly:

- Búzios: `/mineralogy/calcite`, `/mineralogy/dolomite`, `/mineralogy/clay`
- SEAL: `/mineralogy/quartz`, `/mineralogy/clay`, `/mineralogy/calcite`

### Fluids

- `/fluids/Sw`
- `/fluids/So`
- `/fluids/Sg`
- `/rpm_inputs/Kfluid`
- `/rpm_inputs/rho_fluid`

### Diagenetic/frame state

Búzios:

- `/diagenesis/diagenesis_index`
- `/diagenesis/cementation_index`
- `/diagenesis/frame_common_index`
- `/diagenesis/frame_bulk_index`
- `/diagenesis/frame_shear_index`
- `/pore_system/critical_phi`

The three frame indices are standardized, spatially correlated descriptors of unresolved pore geometry and diagenetic variability. They may be used as conditioning variables or omitted in a strict DEM-only baseline; they are not substitutes for pore fractions or aspect ratios.

SEAL:

- `/diagenesis/compaction_index`
- `/diagenesis/cement_fraction`
- `/diagenesis/stress_index`
- `/pore_system/critical_phi`

## Ground truth for scoring only

The following are targets/reference outputs, not model inputs in a blind benchmark:

- `/truth/Kdry`
- `/truth/Gdry`
- `/truth/Ksat`
- `/truth/rho_sat`
- `/truth/Vp`
- `/truth/Vs`
- `/truth/Ip`
- `/truth/Is`
- `/truth/VpVs`

## Example experiment

A clean first test is:

```text
v8 causal inputs
   ↓
DEM candidate
   ↓
Kdry_DEM, Gdry_DEM
   ↓
fluid substitution using v8 fluid state
   ↓
Vp_DEM, Vs_DEM, rho_DEM
   ↓
compare with /truth
```

Later, repeat with soft-sand, constant-cement or other candidate models using exactly the same v8 state.

## Important benchmark rule

Do not train/tune a candidate model on the held-out OOD region using `/truth`. Hyperparameters must be estimated from the designated training region/wells only.


## Extracting an RPM-ready virtual well

Use the v8 NPY extractor with `--mode rpm` to create a depth-aligned CSV containing only conditioning variables and DEM/RPM inputs, without the independent `/truth` targets:

```bash
python scripts/extract_virtual_wells_npy.py MODEL_ROOT \
  --x-m 1200 --y-m 1800 --well-name BUZ_W01_RPM \
  --mode rpm --output wells/BUZ_W01_RPM.csv
```

For a complete audit file including inputs, truth and depth-aligned seismic, omit `--mode rpm` (default is `complete`). Always keep the generated `*_metadata.json`, which records the logical source path, role and units for each CSV column.
