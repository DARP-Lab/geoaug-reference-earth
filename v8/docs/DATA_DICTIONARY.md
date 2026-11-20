# Data dictionary

## HDF5 groups

| Group | Meaning | Typical use |
|---|---|---|
| `/coordinates` | x, y, TVDSS axes | grid geometry |
| `/geology` | surfaces, mask, zones, facies, depositional elements | geological conditioning |
| `/mineralogy` | spatial solid fractions | matrix definition |
| `/pore_system` | porosity, pore-family fractions, aspect ratios, critical porosity | DEM / pore models |
| `/fluids` | saturations and fluid-proneness | fluid substitution |
| `/diagenesis` | cementation, compaction, stress or patchiness state | frame conditioning |
| `/rpm_inputs` | effective matrix/fluid properties plus hard links to key inputs | convenient RPM interface |
| `/truth` | independent rock-physics ground truth | validation target |
| `/mapping` | depth-to-TWT relationship | domain conversion |
| `/seismic/time` | PS01-PS05 and FULL in native TWT | inversion/training input |
| `/seismic/depth_aligned` | noisy stacks mapped back to depth | direct comparison to truth/pseudowells |

## Closure constraints

The following must hold in every valid reservoir voxel:

```text
mineral fractions = 1
Sw + So + Sg = 1
pore_compliant + pore_reference + pore_stiff = 1
aspect_ratio_compliant < aspect_ratio_reference < aspect_ratio_stiff
```

## Density consistency

`rho_sat` is generated from the same porosity, matrix density and fluid density field:

```text
rho_sat = (1 - phi) * rho_matrix + phi * rho_fluid
```

This is why increasing porosity generally lowers bulk density within comparable facies/mineralogical states, while mineralogical changes can legitimately modify that trend.

## Elastic consistency

```text
Vp = sqrt((Ksat + 4/3 Gdry) / rho_sat)
Vs = sqrt(Gdry / rho_sat)
```

These equations are explicitly checked by the validation suite.

## Soft facies diagnostics introduced in v8

`geology/facies` remains the discrete class used for stratigraphic summaries.
The physical-property reference values, however, are mixed continuously from the facies
scores before the final class label is assigned. Two diagnostic volumes expose
that transition state:

| Variable | Meaning | Recommended use |
|---|---|---|
| `geology/facies_confidence` | largest soft facies weight at each voxel | distinguish facies cores from transitions |
| `geology/facies_entropy` | entropy of the soft facies weights | quantify ambiguity/mixing between facies |

These diagnostics are not rock-physics inputs. They allow the validation suite
to verify that the benchmark contains gradual transition regions rather than isolated,
hard-coded property clusters.

## Búzios dry-frame variability

| Variable | Meaning | Recommended use |
|---|---|---|
| `diagenesis/frame_common_index` | spatial variability shared by Kdry and Gdry | preserve regional frame coherence |
| `diagenesis/frame_bulk_index` | independent bulk-frame variability | reproduce observed rho-Vp scatter |
| `diagenesis/frame_shear_index` | independent shear-frame variability | reproduce observed rho-Vs and Vp-Vs scatter |

These fields are standardized, spatially correlated indices. They represent unresolved pore geometry and diagenetic variability. They do not replace the pore-family fractions or aspect ratios used as DEM inputs.
