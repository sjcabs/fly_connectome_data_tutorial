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

All data are read from the public bucket `gs://lee-lab_brain-and-nerve-cord-fly-connectome` without a login. Downloads are cached in a `.cache/` folder next to the notebooks. A few small derived tables ship in [`data/`](data/).

## Status of the chapters

| Chapter | Python | R |
|---|---|---|
| 01 Data access | Runs end to end (about 13 minutes on first run, mostly downloads) | Not yet re-run |
| 02 Neuron morphology | Runs end to end (about 4 minutes; first run also downloads the 2 GB FAFB synapse table). Saved without outputs, because the 3D figures make the file over 200 MB. Two optional extensions are not working: the FAFB to BANC transform cell has lost its line breaks, and the CAVE mesh example needs a BANC token. | Not yet re-run |
| 03 Connectivity analyses | Runs end to end (about 2 minutes after the first download). Saved without outputs for now. | Not yet re-run; its sensory neuron class has the same undercount that was fixed in Python |
| 04 Indirect connectivity | Does not run yet: runs out of memory (over 15 GB) in the first minute | Not yet re-run |
| 05 Transcriptomics | Kept as it is; needs expression tables that are not public yet | Not yet re-run |
| 06 LIF model, 07 weighted linear model | Contributed notebooks from 2026, not yet moved to this environment | |

The setup sections of [`python/README.md`](python/README.md) and [`R/README.md`](R/README.md) still describe last year's Google Colab and `gcloud` login route. Ignore those parts; the steps above replace them.
