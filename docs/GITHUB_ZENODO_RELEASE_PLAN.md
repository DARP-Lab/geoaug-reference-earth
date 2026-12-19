# GitHub and Zenodo publication plan

## Prepared identity

The intended software version is **GeoAug Reference Earth 1.1.0**, containing **GeoAug Benchmark v8**. The earlier private delivery versions are retained in the repository history.

Authors: **Emilson Pereira Leite; José Paulo Marchezi; Maike Antonio Faustino dos Santos**. The order was specified by the project coordinator on 19 December 2026. Their verified ORCIDs are recorded in [AUTHORS.md](../AUTHORS.md) and [CITATION.cff](../CITATION.cff).

## Reviewable package

The scope, checks completed, adopted licenses and record description are collected in [PUBLIC_RELEASE_DRAFT.md](PUBLIC_RELEASE_DRAFT.md). The initial proposed public deposit contains the v8 generators, configuration files, documentation, virtual-well tools and compact validation evidence. Full regional arrays are reproduced locally and may be archived separately later.

## Remaining publication steps

1. Licenses are selected and included: BSD-3-Clause for the software; CC BY 4.0 for original documentation and distributed compact data.
2. Assemble the versioned source archive and verify its manifest.
3. Choose the public repository scope; making the existing repository public also exposes its existing history.
4. If using GitHub–Zenodo integration, connect and enable the repository before publishing the versioned GitHub release. The intended tag for the current software version is `v1.1.0`, after checking that it is still unused.
5. Alternatively, upload the reviewed source archive to a Zenodo software draft. Use the authorship and description in [publication/zenodo-metadata.json](publication/zenodo-metadata.json), setting the actual publication date. The selected license is already included.
6. Publish the record, add the assigned version DOI to the citation metadata, and cite that DOI in manuscripts using the benchmark.

A DOI may be reserved in a Zenodo draft to include it in archive files before publication. It must be described as reserved until the record is published. No DOI has yet been assigned to this preparation.

