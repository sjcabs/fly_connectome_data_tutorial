# Small derived tables used by the reference chapters

| File | What it is | Built by |
|---|---|---|
| `banc_888_neuropil_counts.parquet` | For each BANC neuron in the metadata, the number of output (presynaptic) and input (postsynaptic) synapses it has in each neuropil and side. 612,918 rows, 176,975 neurons, 3 MB. | [`dev/build_neuropil_counts.py`](../../dev/build_neuropil_counts.py), from the public per-neuropil edgelist `neuron_connectivity/v888/banc_888_edgelist_neuropil_v3.feather` |

The chapters use this table to choose neurons by where they make synapses, without reading the 20 GB BANC synapse table.

Note: the counts are sums over that edgelist. They rank neurons in the same order as the `input_connections` and `output_connections` columns of the metadata but are about 1.3 times larger, because the two are counted differently.
