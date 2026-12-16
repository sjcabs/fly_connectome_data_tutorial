---
name: neuroanatomy-plot
description: Draw neurons in 3D from their skeletons, coloured by cell type or by compartment (axon, dendrite), optionally with neuropil meshes and synapses. Use when the user wants to see neurons, check a selection by eye, or show where a neuron's arbours lie.
---

# Plotting neurons

Look at the neurons before you trust any number about them. A plot catches a wrong selection, a fragment or a mislabelled side in seconds.

## Skeletons

A skeleton is a tree of points tracing a neuron's branches, with a radius and a compartment label per point. On the bucket they are SWC files, one per neuron, with positions in **nanometres**.

| Dataset | Path under `compiled_data/` |
|---|---|
| BANC | `banc_888/banc_banc_space_split_swc/<id>_split.swc` (with compartment labels) |
| FAFB | `fafb_783/fafb_fafb_space_swc/<id>.swc` |

Use the split BANC folder: the older `neuron_skeletons` export misses about 12% of neurons.

```python
from workshoplib import select_neurons
from workshoplib.morphology import load_skeleton_nodes
from workshoplib.plotting import plot_neurons

sel = select_neurons("banc_888", "navigation")
nodes = load_skeleton_nodes(sel)                   # downloads up to 30 skeletons
plot_neurons(sel, nodes, colour_by="cell_type").show()
plot_neurons(sel, nodes, colour_by="compartment").show()
```

For anything beyond this, load with navis and convert units first:

```python
import navis
n = navis.read_swc(path, units="nm").convert_units("um")
navis.plot3d(n, backend="plotly")
```

## Neuropil meshes

- FAFB: `fafb_783/obj/neuropils/fafb14_neuropil_<NAME>_raw.obj`.
- BANC: neuroglancer precomputed meshes at `gs://lee-lab_brain-and-nerve-cord-fly-connectome/region_outlines` (311 named regions; `BANC_brain_neuropil` is 3, `BANC_vnc_neuropil` is 4). Read with CloudVolume and `use_https=True` for anonymous access. `reference/python/utils.py` has `read_region_mesh(name)`.

## Rules

1. **Units.** Skeletons are in nm. Convert to micrometres before measuring cable or running NBLAST.
2. **Spaces.** Each dataset has its own coordinate space. Two datasets overlaid without a registration are in different places, not different shapes.
3. **Too many neurons is a mess.** Above about 30, plot a few per type, or plot one side only.
4. **Orientation.** BANC's y axis points down the body; reverse it (`autorange="reversed"`) so the brain is at the top.

Go deeper: reference chapter 02.
