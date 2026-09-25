# Full-resolution data distribution

The full-resolution models are intentionally excluded from GitHub because the volumes are multi-gigabyte.

## Full-resolution model roots after local generation

```text
outputs/full_resolution_models/buzios/Buzios_3x3km/
outputs/full_resolution_models/seal/SEAL_5x5km/
```

## Recommended release model

1. Keep source code, validation logic, documentation, example wells and figures on GitHub.
2. Create a versioned GitHub release (for example `v1.0.0`).
3. Archive that release in Zenodo to obtain a DOI.
4. Deposit the full-resolution datasets in Zenodo if feasible, or in an institutional/project data repository.
5. Publish a checksum manifest and stable download links in this directory.

## Do not upload

Do not commit full `.npy` model trees to ordinary Git history. Git LFS can technically store large files, but it is not the preferred archival mechanism for these multi-gigabyte scientific volumes.
