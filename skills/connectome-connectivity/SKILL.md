---
name: connectome-connectivity
description: Direct (one-synapse) connectivity between groups of neurons, as synapse counts or as a share of each target's input; the strongest inputs and outputs of a group. Use for "how does A connect to B", "what are the main inputs to X", or any connectivity matrix.
---

# Direct connectivity

The edgelist gives, for every connected pair, the number of synapses (`count`) and that number as a share of the postsynaptic neuron's total input (`norm`). Default to `norm`.

## Why input share, not synapse count

A neuron's activity depends on how much of its input a partner supplies. Ten synapses onto a small neuron with 50 inputs is 20% of its drive; ten onto a large one with 5,000 inputs is 0.2%. Raw counts favour big targets.

Normalise over the target's input from **the whole connectome**, never only from the partners in your matrix. Re-normalising inside a block makes every column sum to one and invents strong connections.

## With the lead notebook's helpers

```python
from workshoplib import select_neurons, load_meta
from workshoplib.connectivity import load_edges, group_matrix, top_partners

sel = select_neurons("banc_888", "navigation")
meta = load_meta("banc_888")                 # the full table: partners lie outside the selection
edges = load_edges(sel)                      # every edge into or out of the selection
m = group_matrix(edges, meta, by="cell_type")             # rows pre, columns post, input share
top_partners(edges, meta, direction="inputs", how_many=15)  # who drives the selection
```

`group_matrix` sums synapses between groups and divides by each postsynaptic group's total input.

## Choices that change the answer

- **Aggregation level.** Pooling many neurons can hide a strong type-specific connection: one type's input share inside a pool of 900 neurons looks negligible, while per type it can be several percent. Break a weak pooled edge out per type before you believe it.
- **Threshold.** Connections of fewer than about 5 synapses are often errors of automatic synapse detection. Filter at `count >= 5`, or show the threshold as a choice.
- **Untyped partners.** Report the share of synapses to or from neurons with no type; in the nerve cord it can be most of them.
- **Direction.** Rows are presynaptic, columns postsynaptic. Say so on every axis.

## Limits

Connectivity is anatomy. It does not give the sign of a connection (see `cell-neurotransmitter`), gap junctions, or neuromodulation outside synapses. It says what can talk to what, and how loudly in principle.

Go deeper: reference chapter 03 (`reference/python/fly_connectome_03_connectivity_analyses.ipynb`). Plot with `viz-heatmap` and `viz-network`.
