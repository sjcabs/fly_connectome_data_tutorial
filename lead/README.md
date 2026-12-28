# Lead notebook (SJCABs 2027)

The two-hour session is worked through one notebook, `tutorial.ipynb`. You
choose a group of neurons at the top and carry it through every task. Answers
are in `tutorial_solutions.ipynb`. [`tutorial_completed.ipynb`](tutorial_completed.ipynb)
is a full run with every table and plot, readable on GitHub.

| | Task | Minutes |
|---|---|---|
| | Slides ([`../slides/`](../slides/)): what a connectome is and how it is made | 12 |
| 1 | Choose your neurons | 15 |
| 2 | Morphology, axons and dendrites | 14 |
| 3 | Direct connectivity: normalising, heatmap, network | 15 |
| | Break | 5 |
| 4 | Predictions: transmitters and dense core vesicles | 13 |
| 5 | Influence | 16 |
| 6 | Other animals: *C. elegans* and the segmented worm *Platynereis* | 13 |
| 7 | Paint DCVs in a cell body, train a detector on your painting, run it on other cell bodies; wrap-up | 20 |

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

For task 7, `pixi run -e detect data-detect` downloads its EM images
(383 MB) ahead of time. Otherwise the notebook's first cell starts that
download in the background.

On the course virtual machines this is already done for you. Data is kept in
`~/sjcabs_connectome_data`; set `WORKSHOP_DATA_DIR` to put it somewhere else.

## What is in this folder

- `tutorial.ipynb`, `tutorial_solutions.ipynb`, `tutorial_completed.ipynb`:
  generated from `../dev/tutorial.py` by `../dev/make_notebooks.py`. Edit the
  source, not the notebooks. The completed version needs the `render`
  environment (`pixi run -e render python ../dev/make_notebooks.py --render`),
  which adds kaleido for static plots.
- `images/`: figures from the fly connectomes primer (Bates, Pettit, Jefferis
  and Wilson), used in tasks 1, 2 and 5.
- `workshoplib/`: the helper package the notebook imports. One short module
  per task: `select`, `morphology`, `connectivity`, `predictions`,
  `influence`, `other_species`, plus `data` (downloads) and `plotting`.
- `pixi.toml`, `pixi.lock`: the environment.

## Data

Everything is read without a login: metadata, connectivity, skeletons and
influence tables from the public bucket, and the per-neuron DCV table from
Harvard Dataverse.

An optional "bundle" of files prepared for the presets (all skeletons, synapse
extracts, per-neuron predictions) is built by `../dev/build_bundle.py`. It has
no public home yet. When it does, set `WORKSHOP_BUNDLE_URL` to its folder.
Without it, skeletons are downloaded one by one (up to 30 per selection) and
the synapse check in task 2 is skipped.

## Tests

- `pixi run -e test test` checks every preset against the real metadata.
- `pixi run -e test pytest -q tests -m slow` runs the whole solutions notebook
  for every preset in every dataset, and for a hand-written filter (about ten
  minutes; faster with the bundle).

Task 7 needs the optional `detect` environment (`pixi install -e detect`),
which adds PyTorch, zarr and anywidget. Without it the task's cells are
skipped. Students paint DCVs in one cell body with a small widget
(`workshoplib/paint.py`) that works in JupyterLab, VS Code and Colab. The
expert ground truth (46 hand-painted FAFB somata, 383 MB) comes from the DCV
deposit on Harvard Dataverse. Training takes about 6 minutes on a CPU, seconds
on a GPU.
