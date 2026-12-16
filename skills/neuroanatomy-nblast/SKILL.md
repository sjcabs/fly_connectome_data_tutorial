---
name: neuroanatomy-nblast
description: Compare neuron shapes with NBLAST, to group neurons by morphology, match a neuron across datasets or to light-microscopy data, or check whether a cell-type label fits its shape. Use for morphological similarity or clustering questions.
---

# NBLAST

NBLAST scores how alike two neurons are by comparing the positions and directions of short segments of their skeletons (Costa et al. 2016). An all-by-all score matrix can be clustered into morphological groups, or searched for the best match to a query neuron.

## Code

```python
import navis
nl = navis.read_swc(paths, units="nm").convert_units("um")   # microns FIRST
dp = navis.make_dotprops(nl, k=5, resample=1)                 # k=5 suits dense EM skeletons
S = navis.nblast_allbyall(dp)                                  # normalised scores
S = (S + S.T) / 2                                              # NBLAST is asymmetric
```

R: `nat.nblast::nblast_allbyall(dotprops(neurons, resample = 1))`, then `nhclust()` for Ward clustering.

## Rules

1. **Microns, same space.** NBLAST's scoring was calibrated in micrometres; nanometre input still returns numbers, silently wrong. Neurons from two datasets must be registered into one template first (natverse bridging, `nat.flybrains`).
2. **One side, or mirror.** If the set spans both hemispheres, side becomes the main axis of variation and clusters split by side, not type. Use one side, or mirror one onto the other.
3. **Report a coarse and a fine cut** of the clustering, and compare each with the metadata (`cell_type`, `cell_sub_class`). Where shape and label disagree (a type that splits in two, two types that merge) is the result.
4. **Shape is not identity.** Neurons with near-identical shapes can differ in connectivity and transmitter. Use connectivity to confirm a match.

Go deeper: reference chapter 02, in Python and R. Cite Costa et al. 2016.
