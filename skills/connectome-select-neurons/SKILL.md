---
name: connectome-select-neurons
description: Turn a cell-type name, a class of neurons or a biological question into a checked group of neurons in one connectome, by filtering the metadata. Use whenever an analysis starts from named neurons ("the compass neurons", "LC4", "neurons that drive the legs").
---

# Selecting neurons

Every analysis starts with a group of neurons, and most wrong answers start with the wrong group. Resolve names against the metadata, check what you got, and say what you chose.

## With the lead notebook's helper

```python
from workshoplib import select_neurons
from workshoplib.select import list_presets

list_presets()                                         # named groups and their questions
sel = select_neurons("banc_888", "navigation")         # a preset
sel = select_neurons("fafb_783", {"cell_type": "LC4|LPLC2"})                  # a filter
sel = select_neurons("banc_888", {"super_class": "descending", "side": "left"})
sel.summary()                                          # neurons per type, side, transmitter
sel.ids                                                # ids as text
```

A filter is `{column: pattern}`. A neuron is kept when every column matches its pattern **in full**, so `"PFL"` finds nothing and `"PFL.*"` finds PFL1, PFL2 and PFL3. `|` means or. A list of filters keeps neurons that match any one. The helper refuses an empty group, or one above 2,000 neurons, and suggests close names when nothing matches.

## Rules

1. **Match in full, not by substring.** `str.contains("PAM")` also catches `MeVPaMe1` when the case is ignored. Use `str.fullmatch` or `str.match` with an anchored pattern.
2. **Check that the type exists in this dataset.** Names differ between datasets, and some types are split or merged. Count first; never treat "zero rows" as a finding.
3. **Pick the coarsest column that answers the question.** "Neurons that drive the legs" is `cell_class == "leg_motor_neuron"` (or similar: check the values with `meta["cell_class"].value_counts()`), not a list of 80 type names.
4. **Report both sides.** Most types come in left and right copies. Their agreement is the cheapest replicate you have.
5. **Untyped neurons are real.** Many neurons have no `cell_type`, especially in the nerve cord. Say how many partners were untyped rather than dropping them silently.

## Ends in

A selection with its size, its types and its sides printed, and the filter written down so the analysis can be repeated.
