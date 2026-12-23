---
name: connectome-other-species
description: Run fly connectome code on another animal's connectome (C. elegans, the Drosophila larva, Platynereis, mouse visual cortex), by putting it in the same metadata and edgelist layout. Use when the user asks about a non-fly or non-adult connectome, or wants to compare across animals.
---

# Other animals

The analyses in these skills need only two tables: metadata with one row per neuron (`id`, `cell_type`, a class column) and an edgelist (`pre`, `post`, `count`, `norm`). Put any connectome into that shape and the code runs unchanged.

## *C. elegans*

The adult hermaphrodite (Cook et al. 2019) ships with the OpenWorm `cect` package, so it needs no download.

```python
from workshoplib.other_species import load_celegans
meta, edges = load_celegans()        # 302 neurons plus muscles; chemical synapses
meta.super_class.value_counts()      # sensory, interneuron, motor, muscle, other
```

Each named worm cell is its own type, and left and right partners (AVAL, AVAR) are the nearest thing to a replicate.

## *Platynereis*

The three-day-old larva of the annelid *Platynereis dumerilii* (Verasztó et al. 2025), whole body: neurons plus the muscles, glands and ciliated cells they reach. Two CSVs ship inside `workshoplib`, exported from the authors' compendium ([GitHub](https://github.com/JekelyLab/Platynereis_3D_connectome_2024), doi:10.5281/zenodo.10825370) by `dev/build_platynereis_tables.py`.

```python
from workshoplib.other_species import load_platynereis
meta, edges = load_platynereis()     # 2,675 skeletons, 26,881 synapses
meta.super_class.value_counts()      # interneuron, sensory, fragment, effector, motor, other
```

- `id` is the CATMAID skeleton id; `cell_type` is blank for the 1,440 skeletons the paper left untyped.
- `fragment` skeletons have no cell body and no segment. Keep them for input totals, drop them when grouping by `segment` or `side`.
- `segment` runs episphere (head), segment_0 to segment_3, pygidium (tail). Grouped by segment, most input comes from the same segment.
- `transmitter` is the paper's phenotype call (often just "dense cored vesicles"), not a per-neuron prediction like the fly's.
- Synapse counts are small: the median edge is 1 synapse, so a fly threshold of 5 removes 93% of edges.

## Others

| Animal | Where | Notes |
|---|---|---|
| *Drosophila* larva (Winding et al. 2023) | the paper's supplementary data | brain only, about 3,000 neurons |
| Mouse visual cortex, MICrONS (2025) | [CAVE](https://www.microns-explorer.org/), free login | about 75,000 neurons, with calcium imaging of the same cells |

## What changes between animals

- **Scale.** A worm has 302 neurons, the connected part of a three-day *Platynereis* larva 1,627, a fly about 150,000, the MICrONS millimetre about 75,000 in one small piece of a brain. Thresholds such as "at least 5 synapses" were set for the fly; check the synapse count distribution before reusing them.
- **Completeness.** The worm, *Platynereis* and fly connectomes are whole nervous systems. MICrONS is a piece of cortex: most inputs to its neurons come from outside the volume, so input shares are underestimates.
- **Gap junctions.** The worm connectome includes them (`cect` keeps them separately); the fly and mouse ones do not.
