# GitHub + Zenodo release plan

## Stage 1 — Petrobras technical delivery

Recommended initial state: **private GitHub repository**.

Repository contents:

- code, configs and tests;
- documentation in English and Portuguese;
- figures and quick-validation examples;
- example virtual wells;
- checksums and release notes;
- no full-resolution multi-gigabyte volume trees in Git history.

## Stage 2 — technical acceptance / internal review

Before public release, confirm:

- license;
- final authors and contributor roles;
- acknowledgements;
- Petrobras wording and approval for public dissemination;
- final repository name;
- whether large datasets can be deposited openly.

## Stage 3 — GitHub release

Suggested release tag: `v1.0.0`.

Attach:

- source-code archive;
- English and Portuguese user guides;
- checksum manifest;
- small quick-validation examples.

## Stage 4 — Zenodo DOI

Connect Zenodo to the GitHub repository and archive the tagged release.

The Zenodo record should include:

- software release DOI;
- title and abstract consistent with GitHub;
- full author list and ORCIDs;
- project / funding acknowledgements;
- keywords;
- related identifiers for any full-resolution dataset record.

## Stage 5 — dataset DOI

If the full-resolution volumes are distributed separately, create a dedicated dataset record. Link software and dataset records in both directions using related identifiers.

## Suggested repository name

`geoaug-reference-earth`

The name emphasizes that the primary product is the fully observed Synthetic Reference Earth, while benchmarking is an optional experimental layer.
