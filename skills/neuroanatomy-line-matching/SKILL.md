---
name: neuroanatomy-line-matching
description: Find GAL4 and split-GAL4 driver lines that label a connectome neuron, through NeuronBridge's precomputed matches, and propose sparse split-GAL4 combinations. Use when the user wants genetic access to an EM cell type for an experiment.
---

# From a connectome neuron to a driver line

A connectome identifies a neuron; an experiment needs a fly line that labels it. [NeuronBridge](https://neuronbridge.janelia.org) (Clements et al. 2024) holds precomputed shape matches between EM neurons (hemibrain, FlyWire, MANC) and thousands of FlyLight GAL4 and split-GAL4 lines.

## By hand

Search the cell type or body id at neuronbridge.janelia.org, open the matches, and compare the colour-depth projections by eye.

## In R

```r
library(neuronbridger)                       # natverse/neuronbridger
hits <- neuronbridge_hits(nb.id = "<EM body id>")   # ranked LM matches
neuronbridge_mip(hits$id[1])                # view the top match
# lines that hit the target and avoid off-targets, for a split design
neuronbridge_avoid(search = target_ids, avoid = offtarget_ids)
```

NeuronBridge is keyed by its own ids. FlyWire v783 root ids are often absent: look up the same cell type's hemibrain body id and search with that.

## Cautions

- **A match is a candidate.** Scores rank by shape; confirm visually, and expect lines to label other neurons too.
- **Expression varies.** A line's documented expression can differ from the image, by age, sex or insertion. Check the FlyLight pages.
- **Split predictions are estimates.** The intersection of two lines is predicted from images, not tested.

Cite Clements et al. 2024 and the FlyLight collections used.
