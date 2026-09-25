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
