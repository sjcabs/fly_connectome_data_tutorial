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

## Others

| Animal | Where | Notes |
|---|---|---|
| *Drosophila* larva (Winding et al. 2023) | the paper's supplementary data | brain only, about 3,000 neurons |
| *Platynereis* larva (Verasztó et al. 2025) | the paper's CATMAID project | whole body |
| Mouse visual cortex, MICrONS (2025) | [CAVE](https://www.microns-explorer.org/), free login | about 75,000 neurons, with calcium imaging of the same cells |

## What changes between animals

- **Scale.** A worm has 302 neurons, a fly about 150,000, the MICrONS millimetre about 75,000 in one small piece of a brain. Thresholds such as "at least 5 synapses" were set for the fly; check the synapse count distribution before reusing them.
- **Completeness.** The worm and fly connectomes are whole nervous systems. MICrONS is a piece of cortex: most inputs to its neurons come from outside the volume, so input shares are underestimates.
- **Gap junctions.** The worm connectome includes them (`cect` keeps them separately); the fly and mouse ones do not.
