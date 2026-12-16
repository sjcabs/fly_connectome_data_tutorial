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
| 03 Connectivity analyses | Runs end to end (about 2 minutes after the first download). Saved without outputs for now. | Not yet re-run; sensory class fixed to match Python |
| 04 Indirect connectivity | Runs end to end in about 30 minutes, 20 of them in example 2's loop over 863 abdominal cell types. Edgelists are streamed and filtered to 5 or more synapses, so peak memory stays under 4 GB. Extension 1 selects the pC1 neurons and their sensory inputs; the influence step is left to the reader. | Not yet re-run |
| 05 Transcriptomics | Kept as it is; needs expression tables that are not public yet | Not yet re-run |
| 06 LIF model | Contributed notebook from 2026; runs on Google Colab with Brian2 and its own data, not in this environment | |
| 07 Weighted linear model | Runs up to the validation section, which needs the Frechter et al. (2019) and DoOR response tables; these are not in the public bucket yet | |

The setup sections of [`python/README.md`](python/README.md) and [`R/README.md`](R/README.md) still describe last year's Google Colab and `gcloud` login route. Ignore those parts; the steps above replace them.
