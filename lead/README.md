# Lead notebook (SJCABs 2027)

The two-hour session is worked through one notebook, `tutorial.ipynb`. You
choose a group of neurons at the top and carry it through every task. The same
notebook with the answers filled in is `tutorial_solutions.ipynb`.

| | Task | Minutes |
|---|---|---|
| | Slides: what a connectome is and how it is made | 12 |
| 1 | Choose your neurons | 18 |
| 2 | Morphology, axons and dendrites | 14 |
| 3 | Direct connectivity: normalising, heatmap, network | 18 |
| | Break | 5 |
| 4 | Predictions: transmitters and dense core vesicles | 13 |
| 5 | Influence | 20 |
| 6 | Another animal: *C. elegans* | 10 |
| 7 | Detecting features in EM images (demo, to come) and wrap-up | 10 |

The selection is made in two lines:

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

## What is in this folder

- `tutorial.ipynb`, `tutorial_solutions.ipynb`: generated from
  `../dev/tutorial.py` by `../dev/make_notebooks.py`. Edit the source, not the
  notebooks.
- `workshoplib/`: the helper package the notebook imports. One short module
  per task: `select`, `morphology`, `connectivity`, `predictions`,
  `influence`, `other_species`, plus `data` (downloads) and `plotting`.
- `pixi.toml`, `pixi.lock`: the environment.

## Data

The full metadata and connectivity tables are read from the public bucket.
Smaller files prepared for the presets (skeletons, synapses, per-neuron
predictions) form the "bundle", built by `../dev/build_bundle.py`. Set
`WORKSHOP_BUNDLE_URL` to read the bundle from another location.

The bundle (about 360 MB) is not yet uploaded to its public location, so until
it is, tasks 2 and 4 only run where the bundle has been built locally.

## Tests

- `pixi run -e test test` checks every preset against the real metadata.
- `pixi run -e test pytest -q tests -m slow` runs the whole solutions notebook
  for every preset in every dataset, and for a hand-written filter (about ten
  minutes; needs the bundle).

The optional `detect` environment (`pixi install -e detect`) adds PyTorch for
the feature-detection demo.
