# The datasets

Every connectome below is on the public bucket `gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data/<dataset>/`, in one table layout, open to anyone without a login. Counts are rounded; they move between releases.

| Dataset | Animal | Covers | Imaging | Neurons | Cite |
|---|---|---|---|---|---|
| `banc_888` | female fly | brain and nerve cord | ssTEM, 4 x 4 x 45 nm | about 155,000 | Bates et al. 2026 |
| `fafb_783` | female fly | brain, including the lamina | ssTEM, 4 x 4 x 40 nm | about 139,000 | Dorkenwald et al. 2024; Schlegel et al. 2024; Zheng et al. 2018 |
| `malecns_09` | male fly | brain and nerve cord, no lamina | FIB-SEM | about 165,000 | Berg et al. 2025 |
| `hemibrain_121` | female fly | right half of the central brain | FIB-SEM, 8 x 8 x 8 nm | about 25,000 | Scheffer et al. 2020 |
| `manc_121` | male fly | nerve cord | FIB-SEM | about 23,000 | Takemura et al. 2023; Marin et al. 2024 |
| `fanc_1116` | female fly | nerve cord | ssTEM | about 14,000 | Phelps et al. 2021; Azevedo et al. 2024 |

Files in each folder: `<dataset>_meta.feather` (one row per neuron), a simple edgelist (one row per connected pair: `pre`, `post`, `count`, `norm`), a split edgelist (the same, per axon or dendrite compartment), a synapse table (parquet, tens of GB) and SWC skeletons. BANC names its edgelists `banc_888_edgelist_simple_v3.feather` and `banc_888_edgelist_split_v3.feather`; the others use `<dataset>_simple_edgelist.feather`. `lead/workshoplib/data.py` holds the exact paths.

BANC also publishes precomputed influence tables under `banc_888/influence/`.

## What differs between them

- **Region.** Only BANC and maleCNS hold brain and nerve cord in one animal, so only they can follow a descending command to a leg motor neuron. Only FAFB has the lamina.
- **Sex.** FAFB, hemibrain, BANC and FANC are female; maleCNS and MANC are male. Sexually dimorphic circuits (pC1, P1) need the right one.
- **Imaging.** ssTEM (FAFB, BANC, FANC) resolves synapses finely in x and y, so its transmitter predictions are better. FIB-SEM (hemibrain, MANC, maleCNS) has even resolution in all three axes, so its synapse detection is a little more complete.
- **Proofreading.** Every connectome misses some synapses, and not evenly: the share attached to proofread neurons differs by region and by dataset. Compare the same region across datasets before trusting a small difference.
- **Chemical synapses only.** None of them maps gap junctions. A missing chemical connection does not mean no functional connection.

## Other animals

| Animal | Connectome | Cite |
|---|---|---|
| *C. elegans* hermaphrodite | whole animal, 302 neurons; ships with the OpenWorm `cect` package | Cook et al. 2019 |
| *Drosophila* first-instar larva | brain, about 3,000 neurons | Winding et al. 2023 |
| *Platynereis dumerilii* three-day larva | whole body, 2,675 skeletons: 1,627 neurons plus their muscle and gland targets; ships with `workshoplib` (`load_platynereis`) | Verasztó et al. 2025 |
| Mouse visual cortex (MICrONS) | 1 mm³ of cortex, about 75,000 neurons with matched calcium imaging; reading it needs a free CAVE login | MICrONS Consortium 2025 |

Full references and DOIs are in [`../connectome-citation/references.bib`](../connectome-citation/references.bib).
