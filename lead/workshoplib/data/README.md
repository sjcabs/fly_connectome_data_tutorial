# Data shipped with workshoplib

| File | What | Source |
|---|---|---|
| `platynereis_meta.csv` | One row per skeleton in the three-day *Platynereis dumerilii* larva connectome (2,675): id, name, cell type, class, segment, side, transmitter phenotype | Verasztó et al. (2025) eLife 13:RP97964, doi:[10.7554/eLife.97964](https://doi.org/10.7554/eLife.97964); `supplements/connectome_graph.rds` and `Supplementary_File1.csv` from the authors' [compendium](https://github.com/JekelyLab/Platynereis_3D_connectome_2024) at commit `ab75029`, archived at doi:[10.5281/zenodo.10825370](https://doi.org/10.5281/zenodo.10825370) |
| `platynereis_edges.csv` | Directed edges between those skeletons (14,066; 26,881 synapses): pre, post, count | as above |

Rebuild with `python dev/build_platynereis_tables.py` (needs `rdata`, `pandas`, `requests`).
