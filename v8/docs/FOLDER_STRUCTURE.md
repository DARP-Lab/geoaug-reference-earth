# Full-resolution static model output folder structure

The recommended v8 full-resolution backend writes one NPY volume per variable in a causal directory hierarchy.

## Búzios

```text
outputs/full_resolution_models/buzios/Buzios_3x3km_v8/
├── coordinates/
│   ├── x_m.npy
│   ├── y_m.npy
│   └── z_tvdss_m.npy
├── geology/
│   ├── top_depth_m.npy
│   ├── base_depth_m.npy
│   ├── reservoir_mask.npy
│   ├── zone.npy
│   ├── facies.npy
│   └── depositional_element.npy
├── mineralogy/
│   ├── calcite.npy
│   ├── dolomite.npy
│   └── clay.npy
├── pore_system/
│   ├── phi.npy
│   ├── pore_compliant.npy
│   ├── pore_reference.npy
│   ├── pore_stiff.npy
│   ├── aspect_ratio_compliant.npy
│   ├── aspect_ratio_reference.npy
│   ├── aspect_ratio_stiff.npy
│   └── critical_phi.npy
├── fluids/
│   ├── Sw.npy
│   ├── So.npy
│   └── Sg.npy
├── diagenesis/
│   ├── diagenesis_index.npy
│   ├── frame_common_index.npy
│   ├── frame_bulk_index.npy
│   ├── frame_shear_index.npy
│   ├── cementation_index.npy
│   └── patch_saturation_index.npy
├── rpm_inputs/
│   ├── Kmatrix.npy
│   ├── Gmatrix.npy
│   ├── rho_matrix.npy
│   ├── Kfluid.npy
│   └── rho_fluid.npy
├── truth/
│   ├── Kdry.npy
│   ├── Gdry.npy
│   ├── Ksat.npy
│   ├── rho_sat.npy
│   ├── Vp.npy
│   ├── Vs.npy
│   ├── Ip.npy
│   ├── Is.npy
│   └── VpVs.npy
├── mapping/
│   ├── twt_s.npy
│   ├── top_twt_s.npy
│   └── base_twt_s.npy
├── seismic/
│   ├── time/
│   │   ├── twt_s.npy
│   │   ├── PS01.npy ... PS05.npy
│   │   ├── PS01_clean.npy ... PS05_clean.npy
│   │   ├── FULL.npy
│   │   └── FULL_clean.npy
│   └── depth_aligned/
│       ├── PS01.npy ... PS05.npy
│       └── FULL.npy
└── metadata/
    ├── model.json
    ├── resolved_config.json
    └── seismic.json
```

## SEAL

The structure is identical, except that:

```text
mineralogy/
├── quartz.npy
├── clay.npy
└── calcite.npy

diagenesis/
├── compaction_index.npy
├── cement_fraction.npy
└── stress_index.npy

fluids/
└── gas_probability.npy   # in addition to Sw/So/Sg
```

## Why this organization

- Every file has one clear physical meaning.
- Users can load only the required inputs instead of a monolithic file.
- Inputs and scoring truth are physically separated.
- Seismic native time products are separated from depth-aligned convenience products.
- The same folder hierarchy is shared by Búzios and SEAL whenever the physics is conceptually common.
- The three Búzios frame indices preserve spatially correlated dry-frame variability calibrated against real-well DT-DTS-RHOB scatter.


## Virtual-well extraction additions

- `scripts/extract_virtual_wells_npy.py`: complete NPY virtual-well extractor (single or batch).
- `examples/virtual_well_locations.csv`: batch-location template.
- `examples/quick_validation_buzios_complete_virtual_well.csv`: complete Búzios quick-validation example.
- `examples/quick_validation_seal_complete_virtual_well.csv`: complete SEAL quick-validation example.
- `docs/GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.md`: editable one-page guide source.
- `docs/GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.md`: one-page virtual-well guide; a PDF copy is in the definitive project package.
