---
name: dcv-data
description: Dense core vesicle (DCV) detections in FAFB and BANC, a measure of each neuron's neuropeptidergic capacity; per-neuron and per-type tables, the DCV-rich call, and how to cite them. Use for neuropeptides, neuromodulation, DCV-rich or DCV-poor cell types.
---

# Dense core vesicles

Neurons store neuropeptides and monoamines in dense core vesicles. A 2.5D U-Net, trained for each connectome, found about 211 million DCVs in FAFB and 225 million in BANC (Azatian, Delgado et al. 2026). A neuron's DCV density estimates its capacity to release neuropeptides. It does not say which neuropeptide.

## Where it is

| Resource | Holds |
|---|---|
| Harvard Dataverse, [doi:10.7910/DVN/AJTJKJ](https://doi.org/10.7910/DVN/AJTJKJ), version 1.0 | Every detection, per-neuron and per-type tables, thresholds, ground truth, detector weights |
| Neuroglancer layers, `gs://fly_dense_core_vesicles/` | Detector output over the whole EM volume |
| [htem/dcvdetect](https://github.com/htem/dcvdetect) | The trained detectors as a Python package |

Start with the per-neuron supplemental tables (`supplemental_data_file_1.csv` BANC, `_2.csv` FAFB, about 40 MB each). The whole-cell detection files are 70 to 112 GB per dataset; never load them whole.

```python
from workshoplib import select_neurons
from workshoplib.predictions import load_predictions
pred = load_predictions(select_neurons("banc_888", "neuropeptides"))
pred[["cell_type", "dcv_density", "dcv_rich", "soma_np_share", "known_peptides"]]
```

`load_predictions` downloads the per-neuron table once.

## Ground truth and training a detector

The deposit also holds the hand-painted cutouts the detector learned from (`dcv_data/ground_truth/`): Zarr volumes with EM at `volumes/em` and paint at `volumes/dcv_annot`, indexed (z, y, x). Somata: 46 FAFB cell bodies (383 MB, Dataverse file 14482832, 8 x 8 x 40 nm) and 46 BANC (1.4 GB, file 14482829), 6 sections each, with a soma mask at `volumes/cell_seg`; only DCVs inside the mask were painted, so score inside it. Whole-cell neuropil cutouts: 8 FAFB (76 MB, file 14482830) and 4 BANC (58 MB, file 14482831), painted across the whole field. Painted objects under about 50 nm were dropped.

`workshoplib.detect` (lead environment `detect`) loads them (cropped to the soma), trains a small 2D U-Net inside the mask and scores it by object F1 (centres matched within 4 pixels); `workshoplib.paint.Painter` paints new ground truth in a notebook:

```python
from workshoplib import detect
somata = detect.load_ground_truth("fafb_783")          # kind="cell" for the neuropil cutouts
train = detect.sections(somata, ["dcvsoma338", "dcvsoma346", "dcvsoma307"])
model = detect.unet(); detect.train(model, *train, steps=300)
detect.evaluate(model, somata, ["dcvsoma2", "dcvsoma279"], threshold=0.5)
```

When adding new painted examples to a trained network, train on them together with the old examples (`detect.combine`); training on the new ones alone makes it forget.

Hold out whole cutouts for testing, never sections of a training cutout: neighbouring sections are near copies.

## Rules

1. **Read ids as text.** They are 64-bit; a float conversion breaks joins silently.
2. **DCV-rich is a call on cell types, not neurons.** A type is DCV-rich when the median soma neuropeptidergic DCV density of its neurons passes a cut set per dataset (in `peptidergic_threshold.json` in the deposit; read it, do not quote it from memory). `dcv_rich` in the tables already applies it. Not DCV-rich does not mean DCV-poor.
3. **Never compare raw densities between FAFB and BANC.** The two detectors do not share a scale. Compare ranks or within-dataset percentiles.
4. **Sensory neurons have no soma in the volume.** Their score is axonal and uses a different cut. Exclude `flow == "afferent"` from soma analyses.
5. **Work in log space.** Densities span orders of magnitude. A missing value is unmeasured, not zero.

## Cite

Azatian, Delgado et al. 2026 (bioRxiv) for the method and results, and the Dataverse deposit with the version you used. Keys in [`../connectome-citation/references.bib`](../connectome-citation/references.bib).
