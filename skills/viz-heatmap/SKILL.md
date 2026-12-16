---
name: viz-heatmap
description: Draw a connectivity (or any group-by-group) matrix as a heatmap, clustered so that similar rows and columns are adjacent. Use whenever a matrix is shown.
---

# Heatmaps

An unordered heatmap shows noise. Cluster both axes, unless their order means something (layers, hops, anatomy from front to back).

## Defaults

- Rows presynaptic, columns postsynaptic, and say so on the axes.
- Values: input share (`norm`), not synapse count, unless asked.
- Order: Ward clustering of rows by their row vectors and columns by their column vectors.
- Colour: one continuous sequential scale (viridis or magma), starting at zero.
- Many rows: drop tick labels above about 50 and rely on hover.

## Code

```python
import plotly.express as px
from scipy.cluster.hierarchy import linkage, leaves_list

def cluster_order(m):
    """Row and column order from Ward clustering (needs at least 2 of each)."""
    rows = leaves_list(linkage(m.values, "ward")) if len(m) > 2 else range(len(m))
    cols = leaves_list(linkage(m.values.T, "ward")) if m.shape[1] > 2 else range(m.shape[1])
    return m.iloc[list(rows), list(cols)]

m = cluster_order(matrix)        # e.g. group_matrix(...) from connectome-connectivity
px.imshow(m, color_continuous_scale="Viridis", aspect="auto",
          labels={"x": "postsynaptic", "y": "presynaptic", "color": "share of input"}).show()
```

The lead notebook's `workshoplib.plotting.plot_matrix(matrix)` draws the same heatmap without clustering.

## Two traps

1. **A few huge values flatten the rest.** Cap the colour scale at the 99th percentile, or show `log10`, and say which.
2. **Clustering finds clusters in anything.** A dendrogram is a way to order the matrix, not evidence of cell classes. To claim groups, compare against the metadata (`cell_class`, `side`) or repeat in a second dataset.

When rows carry a category bar (cell class, side), keep each category together and cluster within it, or the bar turns into a barcode.
