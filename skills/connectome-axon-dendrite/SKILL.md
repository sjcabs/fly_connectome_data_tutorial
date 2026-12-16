---
name: connectome-axon-dendrite
description: Split neurons into axon and dendrite, and split connections by the compartment each synapse lands on (axon to dendrite, axon to axon, and so on). Use for questions about neuron polarity, inputs onto axons, or compartment-specific connectivity.
---

# Axons and dendrites

Insect neurons are polarised, but not cleanly: both axon and dendrite can carry inputs and outputs. So every connection has a configuration, presynaptic compartment to postsynaptic compartment. Axon to dendrite is the textbook feed-forward case; axo-axonic input often gates output, and dendro-dendritic connections are often local.

## How the split is made

Synapse flow centrality (Schneider-Mizell et al. 2016). Root the skeleton at the soma, mark each input and output synapse, and count, for every node, how many input-to-output paths pass through it. Cut at the node of maximum flow: the output-rich side is the axon, the input-rich side the dendrite, and the cable from the soma to the cut is the primary neurite.

A segregation index scores how cleanly inputs and outputs separate. Near zero means the neuron is not polarised (many local neurons), and a two-way split means little; say so.

## Data

- **Skeletons with compartment labels.** BANC: `banc_888/banc_banc_space_split_swc/<id>_split.swc`. The SWC `label` column: 0 unknown, 2 axon, 3 dendrite, 4 primary dendrite, 7 primary neurite.
- **Split edgelist.** `pre`, `pre_label`, `post`, `post_label`, `count`, `norm`. Labels are `axon`, `dendrite`, `primary.dendrite`, `primary.neurite` and `unknown`; treat `primary.dendrite` as dendrite for a two-way split.

```python
from workshoplib import select_neurons
from workshoplib.morphology import load_skeleton_nodes, compartment_cable, load_synapses, synapse_compartments

sel = select_neurons("banc_888", "navigation")
nodes = load_skeleton_nodes(sel)          # skeleton nodes with a compartment column
compartment_cable(nodes)                  # cable length per neuron and compartment
syn = load_synapses(sel)                  # needs the workshop bundle; None without it
if syn is not None:
    synapse_compartments(sel, syn)        # where inputs and outputs fall
```

Compartment connectivity from the split edgelist:

```python
import pyarrow.feather as feather, pyarrow.compute as pc, pyarrow as pa
from workshoplib import fetch
t = feather.read_table(fetch("banc_888", "edgelist_split"))
ids = pa.array(sel.ids, pa.string())
t = t.filter(pc.is_in(t["post"], value_set=ids)).to_pandas()
t.groupby(["pre_label", "post_label"])["count"].sum().unstack(fill_value=0)
```

To split a neuron yourself, use `navis.split_axon_dendrite(neuron)` on a skeleton with connectors attached. Do not write new flow-centrality code.

## Limits

The split is computed, not observed. It fails on unpolarised neurons and on fragments cut by the edge of the volume. Check a few neurons by eye (`neuroanatomy-plot`) before reporting compartment results.

Go deeper: reference chapter 02 (`reference/python/fly_connectome_02_neuron_morphology.ipynb`). Cite Schneider-Mizell et al. 2016.
