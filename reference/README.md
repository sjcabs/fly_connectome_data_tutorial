# Reference tutorial

Longer chapters, in Python and R, that go deeper than the two-hour lead notebook in [`lead/`](../lead/). They are last year's chapters, being brought up to date for SJCABs 2027.

## Setup

One [Pixi](https://pixi.sh) environment holds both Python and R, with a lockfile.

```bash
cd reference
pixi install        # once; about 3.5 GB
pixi run r-extra    # once; R packages that conda-forge does not carry (natverse, influencer)
pixi run lab        # opens JupyterLab
```

All data are read from the public bucket `gs://lee-lab_brain-and-nerve-cord-fly-connectome` without a login. Downloads are cached in a `.cache/` folder next to the notebooks.

## Status of the chapters

| Chapter | Python | R |
|---|---|---|
| 01 Data access | Runs end to end (about 13 minutes on first run, mostly downloads) | Not yet re-run |
| 02 Neuron morphology | Being repaired: runs up to the region meshes, which have moved in the bucket | Not yet re-run |
| 03 Connectivity analyses | Not yet repaired; needs more than 15 GB of memory as written | Not yet re-run |
| 04 Indirect connectivity | Not yet re-run | Not yet re-run |
| 05 Transcriptomics | Does not run: its expression tables are not in the public bucket | Not yet re-run |
| 06 LIF model, 07 weighted linear model | Contributed notebooks from 2026, not yet moved to this environment | |

The setup sections of [`python/README.md`](python/README.md) and [`R/README.md`](R/README.md) still describe last year's Google Colab and `gcloud` login route. Ignore those parts; the steps above replace them.
