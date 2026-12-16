---
name: connectome-choose-dataset
description: Choose which connectome can answer a question, and state the evidence for the choice (region covered, sex, whether the cell type is annotated there, imaging method). Use at the start of any analysis where the user has not named a dataset.
---

# Choosing a dataset

A connectome can answer a question confidently and wrongly if it lacks the tissue, the sex or the annotation the question needs. Choose before you compute, and write down why.

## Decision order

1. **Does it contain the region?** Brain and nerve cord together: `banc_888` (female) or `malecns_09` (male). Brain only: `fafb_783`. Lamina: only `fafb_783`. Nerve cord only: `manc_121` or `fanc_1116`.
2. **Is the cell type annotated there?** Check the metadata; do not assume. A type named in one dataset may be split, merged or absent in another.
   ```python
   from workshoplib import load_meta
   for ds in ["banc_888", "fafb_783"]:
       m = load_meta(ds)
       print(ds, m["cell_type"].str.fullmatch("PFL3", na=False).sum())
   ```
3. **Does sex matter?** For dimorphic circuits (P1/pC1, fruitless-positive neurons) match the sex, or compare one female and one male dataset.
4. **What is the measurement?** Transmitter predictions are better in ssTEM data (FAFB, BANC, FANC). Fine synapse counts are a little more complete in FIB-SEM data (hemibrain, MANC, maleCNS).
5. **One animal is one sample.** Use the left and right sides as a matched pair, and a second dataset as a replicate. A result that holds in BANC and FAFB is worth more than either alone.

For a metadata-only question (how many neurons of a type, which transmitter is predicted) answer across every dataset that has the type.

## Ends in

A named dataset, or a pair, with one sentence of evidence: "BANC, because the question follows descending neurons into the nerve cord, which FAFB lacks."

Details of each dataset: [datasets.md](datasets.md).
