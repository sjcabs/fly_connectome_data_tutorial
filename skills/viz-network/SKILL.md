---
name: viz-network
description: Draw a connectivity matrix as a network diagram, with arrows from presynaptic to postsynaptic groups and line width for strength. Use for small circuits (up to about 30 groups) where the paths matter more than the numbers.
---

# Network diagrams

A network diagram shows paths, loops and hubs that a heatmap hides. It stops working above about 30 nodes; use a heatmap there.

```python
from workshoplib.plotting import plot_graph
plot_graph(matrix, minimum=0.02, title="EPG, PEN and PFL, share of input").show()
```

`matrix` is a group-by-group matrix (rows pre, columns post), such as `group_matrix(...)` from `connectome-connectivity`. Only edges at or above `minimum` are drawn; if none reach it, the 30 strongest are drawn instead.

For finer control, build it with networkx and plotly:

```python
import networkx as nx
g = nx.DiGraph()
for pre, row in matrix.iterrows():
    for post, w in row.items():
        if w >= 0.02 and pre != post:
            g.add_edge(pre, post, weight=w)
pos = nx.spring_layout(g, weight="weight", seed=1)    # fix the seed so the layout repeats
```

## Choices to state

- **Threshold.** The picture depends on it. Give the value in the title.
- **Self-connections.** Recurrent input within a type is often the strongest edge. Draw it as a loop or list it, but do not drop it silently.
- **Colour.** Colour edges by the presynaptic group's predicted transmitter (see `cell-neurotransmitter`) to show likely sign; say that the sign is predicted.
- **Layout.** A spring layout has no meaning in its positions. For a feed-forward circuit, place sensory groups left and output groups right.
