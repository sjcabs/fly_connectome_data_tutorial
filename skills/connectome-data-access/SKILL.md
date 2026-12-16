---
name: connectome-data-access
description: Read connectome data (neuron metadata, edgelists, skeletons, synapses) from the public SJCABs bucket without a login, and know when a live source such as CAVE, neuPrint or FlyWire Codex is needed instead. Use for any data pull, before writing analysis code.
---

# Getting connectome data

Six fly connectomes are in one public Google Cloud bucket, in one table layout:
`gs://lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data/<dataset>/`. Anyone can read it, with no account. The datasets and their files are listed in [`../connectome-choose-dataset/datasets.md`](../connectome-choose-dataset/datasets.md).

## The tables

| Table | One row per | Key columns |
|---|---|---|
| meta (`.feather`) | neuron | `<dataset>_id`, `flow`, `super_class`, `cell_class`, `cell_sub_class`, `cell_type`, `side`, `neurotransmitter_predicted` |
| simple edgelist (`.feather`) | connected pair of neurons | `pre`, `post`, `count` (synapses), `norm` (`count` as a share of the target's total input) |
| split edgelist (`.feather`) | pair and compartment | as above, plus `pre_label`, `post_label` (axon, dendrite, ...) |
| synapses (`.parquet`) | synapse | partner ids, position in nm, neuropil, transmitter scores |
| skeletons (`.swc`, one per neuron) | node | position in nm, radius, parent, compartment label |

The metadata hierarchy runs from coarse to fine: `flow` (afferent, intrinsic, efferent) > `super_class` > `cell_class` > `cell_sub_class` > `cell_type`. Use the coarsest level that answers the question.

## Read it

In Python, use the lead notebook's helpers. They download each file once and keep it in `~/sjcabs_connectome_data` (set `WORKSHOP_DATA_DIR` to move it).

```python
from workshoplib import load_meta, fetch
import pyarrow.feather as feather

meta = load_meta("banc_888")                    # adds an "id" column, ids as text
edges = feather.read_table(fetch("banc_888", "edgelist"),
                           columns=["pre", "post", "count", "norm"]).to_pandas()
```

A whole-brain edgelist does not fit in a laptop's memory as a pandas table (maleCNS: 143 million rows). Filter while reading: `reference/python/utils.py` has `read_edgelist(path, gcs, min_count=5)`, which streams the file and keeps only the rows you ask for. For the synapse table, never load the file: read the columns you need with a `filters=` on neuron id (`pyarrow.parquet.read_table`).

Raw access, for a file the helpers do not cover:

```python
import gcsfs
fs = gcsfs.GCSFileSystem(token="anon")
fs.ls("lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data/banc_888")
```

In R, see `reference/R/` chapter 01.

## Rules that save an afternoon

1. **Read neuron ids as text.** Ids are 64-bit integers; R and some pandas joins turn them into floats and lose the last digits, so joins fail with no error.
2. **Each dataset has its own id column** (`banc_888_id`, `fafb_783_id`, ...). `load_meta` copies it to a column called `id`.
3. **The bucket is a frozen snapshot.** It is versioned (the number after the dataset name) so results can be repeated. Live annotation moves on; state the version you used.
4. **An edgelist includes fragments that are not in the metadata.** Keep only edges whose `pre` and `post` are both in `meta` before you compute anything over the whole network.

## When you need a live source

| Need | Source | Login |
|---|---|---|
| The latest proofreading or annotation for FAFB or BANC | [CAVE](https://caveconnectome.github.io/CAVEclient/) | free token |
| hemibrain, MANC, maleCNS, with Cypher queries | [neuPrint](https://neuprint.janelia.org) | free token |
| Browse and download FAFB and BANC | [FlyWire Codex](https://codex.flywire.ai) | Google sign-in |
| What a cell type is, with literature | [Virtual Fly Brain](https://www.virtualflybrain.org) | none |

Prefer the bucket. A live source changes under you, and its answers will not match the notebooks.
