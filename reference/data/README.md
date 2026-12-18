# Small derived tables used by the reference chapters

| File | What it is | Built by |
|---|---|---|
| `banc_888_neuropil_counts.parquet` | For each BANC neuron in the metadata, the number of output (presynaptic) and input (postsynaptic) synapses it has in each neuropil and side. 612,918 rows, 176,975 neurons, 3 MB. | [`dev/build_neuropil_counts.py`](../../dev/build_neuropil_counts.py), from the public per-neuropil edgelist `neuron_connectivity/v888/banc_888_edgelist_neuropil_v3.feather` |
| `behaviour/frechter_2019_lhn_spikes.csv` | Spike counts of 249 recorded lateral horn neurons to 59 odours (one row per cell), with cell types for the 145 dye-filled cells. | [`dev/build_odour_tables.R`](../../dev/build_odour_tables.R), from `lhn_odour_responses` and `most.lhns` in the [lhns](https://github.com/jefferislab/lhns) R package. Frechter et al. 2019, *eLife* 8:e44590, [doi:10.7554/eLife.44590](https://doi.org/10.7554/eLife.44590) |
| `behaviour/door_orn_responses.csv` | Olfactory receptor neuron responses to 39 of those odours, one column per glomerulus (`ORN_DA4m` and so on). | Same script, from the globally normalised consensus matrix in [DoOR.data](https://github.com/ropensci/DoOR.data). Münch & Galizia 2016, *Sci Rep* 6:21841, [doi:10.1038/srep21841](https://doi.org/10.1038/srep21841) |
| `behaviour/frechter_2019_odours.csv` | The 59 odours: name, the code used as a column name, CAS number and InChIKey (joins the two tables above). | Same script, odour identities from DoOR's `odor.csv` |

The neuropil table lets the chapters choose neurons by where they make synapses, without reading the 20 GB BANC synapse table.

Note: the counts are sums over that edgelist. They rank neurons in the same order as the `input_connections` and `output_connections` columns of the metadata but are about 1.3 times larger, because the two are counted differently.

The odour tables feed chapter 07, which checks its linear model against measured LHN responses. Recordings that lhns does not type (104 of 249) have no cell type. Codes follow DoOR, including its CAS number for pyridine (152758-95-7; the usual one is 110-86-1).
