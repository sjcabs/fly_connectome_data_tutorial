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

All data are read from the public bucket `gs://lee-lab_brain-and-nerve-cord-fly-connectome` without a login. Downloads are cached in a `.cache/` folder next to the Python notebooks, and in R's user cache folder (`tools::R_user_dir("sjcabs", "cache")`) for the R chapters. A few small derived tables ship in [`data/`](data/).

## Status of the chapters

| Chapter | Python | R |
|---|---|---|
| 01 Data access | Runs end to end (about 13 minutes on first run, mostly downloads) | Knits end to end (under a minute). BANC mushroom body calyx neurons are chosen from the neuropil counts table in `data/`, so the partner-is-a-Kenyon-cell filter applies only to other datasets. |
| 02 Neuron morphology | Runs end to end (about 4 minutes; first run also downloads the 2 GB FAFB synapse table). Saved without outputs, because the 3D figures make the file over 200 MB. Two optional extensions are not working: the FAFB to BANC transform cell has lost its line breaks, and the CAVE mesh example needs a BANC token. | Knits end to end (about 5 minutes; the first run also downloads the 2 GB FAFB synapse table). The BANC mesh example is skipped when no CAVE token is set. |
| 03 Connectivity analyses | Runs end to end (about 2 minutes after the first download). Saved without outputs for now. | Knits end to end (about 4 minutes) |
| 04 Indirect connectivity | Runs end to end in about 30 minutes, 20 of them in example 2's loop over 863 abdominal cell types. Edgelists are streamed and filtered to 5 or more synapses, so peak memory stays under 4 GB. Extension 1 selects the pC1 neurons and their sensory inputs; the influence step is left to the reader. | Knits end to end (about 11 minutes; the first run also downloads the 3.4 GB maleCNS edgelist). Needs the Python influence calculator: `influencer::install_python_influence_calculator()`. |
| 05 Transcriptomics | Kept as it is; needs expression tables that are not public yet | Not yet re-run |
| 06 LIF model | Contributed notebook from 2026; runs on Google Colab with Brian2 and its own data, not in this environment | |
| 07 Weighted linear model | Runs end to end. The validation section reads odour response tables built from the lhns package (Frechter et al. 2019) and DoOR, in `data/behaviour/` | |

The setup sections of [`python/README.md`](python/README.md) and [`R/README.md`](R/README.md) still describe last year's Google Colab and `gcloud` login route. Ignore those parts; the steps above replace them.
