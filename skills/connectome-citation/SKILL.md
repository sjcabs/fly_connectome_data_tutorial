---
name: connectome-citation
description: Cite the datasets, predictions and methods behind a connectome result, with correct DOIs. Use whenever an answer or report uses connectome data, and when the user asks for references.
---

# Citing

Every connectome result rests on a dataset, usually some predictions, and a method. Cite all three. Thousands of people proofread these datasets; the citation is how that work counts.

## What to cite

| Used | Cite (keys in [references.bib](references.bib)) |
|---|---|
| BANC | `bates2026banc`; `bates2026banc_dataverse` for its deposited tables |
| FAFB / FlyWire | `dorkenwald2024flywire`, `schlegel2024flywire`, `zheng2018fafb` |
| maleCNS | `berg2025malecns` |
| hemibrain | `scheffer2020hemibrain` |
| MANC | `takemura2023manc`, `marin2024manc` |
| FANC | `phelps2021fanc`, `azevedo2024fanc` |
| Transmitter predictions | `eckstein2024transmitters` |
| DCV detections | `azatiandelgado2026dcv`, `azatiandelgado2026dcv_dataverse` (with the version) |
| Axon and dendrite split | `schneidermizell2016polarity` |
| Influence | `bates2026banc`, and the [ConnectomeInfluenceCalculator](https://github.com/DrugowitschLab/ConnectomeInfluenceCalculator) by name |
| NBLAST | `costa2016nblast` |
| NeuronBridge | `clements2024neuronbridge` |
| *C. elegans*, larva, *Platynereis*, MICrONS | `cook2019celegans`, `winding2023larva`, `veraszto2025platynereis` (tables: `veraszto2025platynereiscode`), `microns2025` |

Software (navis, the natverse, pandas) is cited by name and version.

## Rules

1. **Cite only what you can check.** Every DOI in `references.bib` was checked. For anything else, find the paper and confirm the DOI resolves to it before citing. Never write a DOI from memory.
2. **Say where a citation came from.** A reference found by web search, or through Virtual Fly Brain, is marked as such.
3. **State the version** of every dataset: `banc_888`, not "BANC".
4. **Cell-type papers.** When a result is about a named cell type, cite the paper that defined or characterised it. Virtual Fly Brain lists them for each type.
