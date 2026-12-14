# Lead notebook (SJCABs 2027)

The two-hour session is worked through one notebook, `tutorial.ipynb` (being
written; this folder currently holds its environment and helper package). You
choose a group of neurons at the top and carry it through every task:

```python
DATASET = "banc_888"         # or "fafb_783"
SELECTION = "navigation"     # a preset name, or a filter such as
                             # {"cell_type": "LC4|LPLC2"}
sel = select_neurons(DATASET, SELECTION)
```

| Preset | Question | Datasets |
|---|---|---|
| `navigation` (default) | How does the fly keep track of where it is heading? | BANC, FAFB |
| `learning` | Where do teaching signals meet memory? | BANC, FAFB |
| `vision` | How are visual features such as looming read out? | BANC, FAFB |
| `olfaction` | How is an odour passed from the antenna into the brain? | BANC, FAFB |
| `neuropeptides` | Which neurons release hormones and peptides? | BANC, FAFB |
| `flight` | How does the haltere steer the wings and head? | BANC |
| `walking` | How do commands from the brain reach the legs? | BANC |

A filter is a dictionary of `{column: pattern}` on the metadata table. A neuron
is kept when every column matches its pattern in full; `|` means "or" and `.*`
means "anything". Selections that are empty or larger than 2,000 neurons are
refused with advice on how to fix them.

## Setup

The environment is managed with [Pixi](https://pixi.sh) and pinned by
`pixi.lock`. Python comes from conda-forge and every package from PyPI.

```bash
cd lead
pixi install          # build the environment from the lockfile
pixi run data         # download the metadata tables (about 70 MB)
pixi run lab          # open the notebook in JupyterLab
```

On the course virtual machines this is already done for you. Data is kept in
`~/sjcabs_connectome_data`; set `WORKSHOP_DATA_DIR` to put it somewhere else.

`pixi run -e test test` checks every preset against the real data. The
optional `detect` environment (`pixi install -e detect`) adds PyTorch for the
feature-detection demo.
