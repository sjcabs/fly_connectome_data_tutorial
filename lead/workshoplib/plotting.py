"""Plots used in the workshop, drawn with Plotly so they can be rotated and
hovered over in the notebook."""

from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .morphology import COMPARTMENT_COLOURS, COMPARTMENTS, spread_across_types

# Drawing hundreds of skeletons makes the notebook slow, so plots show at most
# this many neurons, spread across the cell types.
MAX_NEURONS_PLOTTED = 40


def skeleton_lines(nodes: pd.DataFrame) -> pd.DataFrame:
    """Turn a node table into line segments: each node joined to its parent.

    Returns x, y, z arrays with a gap (NaN) after every segment, plus the
    compartment of each segment, ready for a 3D line plot.
    """
    parents = nodes[["id", "node_id", "x", "y", "z"]].rename(
        columns={"node_id": "parent_id", "x": "px", "y": "py", "z": "pz"}
    )
    segments = nodes.merge(parents, on=["id", "parent_id"], how="inner")
    segments["compartment"] = segments["label"].map(COMPARTMENTS).fillna("unknown")
    return segments


def line_trace(segments: pd.DataFrame, name: str, colour: str) -> go.Scatter3d:
    gap = np.full(len(segments), np.nan)
    coordinates = {
        axis: np.column_stack([segments[axis], segments[f"p{axis}"], gap]).ravel() / 1000
        for axis in "xyz"
    }
    return go.Scatter3d(
        x=coordinates["x"], y=coordinates["y"], z=coordinates["z"],
        mode="lines", line={"color": colour, "width": 2}, name=name, hoverinfo="name",
    )


def plot_neurons(selection, nodes: pd.DataFrame, colour_by: str = "cell_type") -> go.Figure:
    """A 3D plot of the selection's skeletons (axes in micrometres).

    colour_by="cell_type" gives each cell type a colour;
    colour_by="compartment" colours axon, dendrite and the rest.
    """
    if colour_by not in ("cell_type", "compartment"):
        raise ValueError("colour_by must be 'cell_type' or 'compartment'")
    available = selection.meta[selection.meta["id"].isin(nodes["id"].unique())]
    shown_ids = spread_across_types(available, MAX_NEURONS_PLOTTED)
    segments = skeleton_lines(nodes[nodes["id"].isin(shown_ids)])
    segments = segments.merge(selection.meta[["id", "cell_type"]], on="id", how="left")
    segments["cell_type"] = segments["cell_type"].fillna("unknown")

    figure = go.Figure()
    if colour_by == "compartment":
        for compartment, colour in COMPARTMENT_COLOURS.items():
            part = segments[segments["compartment"] == compartment]
            if len(part):
                figure.add_trace(line_trace(part, compartment, colour))
    else:
        palette = px.colors.qualitative.Dark24
        for number, (cell_type, part) in enumerate(segments.groupby("cell_type")):
            figure.add_trace(line_trace(part, str(cell_type), palette[number % len(palette)]))
    figure.update_layout(
        title=f"{len(shown_ids)} of {len(selection)} neurons, {selection.dataset}",
        scene={
            "aspectmode": "data",
            "xaxis": {"visible": False}, "yaxis": {"visible": False, "autorange": "reversed"},
            "zaxis": {"visible": False},
        },
        height=600, margin={"l": 0, "r": 0, "t": 40, "b": 0},
    )
    return figure


def plot_matrix(
    matrix: pd.DataFrame,
    title: str = "",
    colour_label: str = "share of input",
    row_label: str = "presynaptic (source)",
    column_label: str = "postsynaptic (target)",
) -> go.Figure:
    """A heatmap of a matrix; by default a connectivity matrix (rows = pre,
    columns = post)."""
    if matrix.empty:
        print("Nothing to plot: these neurons have no connections of this kind.")
        return go.Figure()
    figure = px.imshow(
        matrix, color_continuous_scale="Viridis", aspect="auto",
        labels={"x": column_label, "y": row_label, "color": colour_label},
        title=title,
    )
    figure.update_layout(height=max(400, 18 * len(matrix) + 150))
    return figure


def plot_graph(matrix: pd.DataFrame, minimum: float | None = 0.02, title: str = "") -> go.Figure:
    """Draw a connectivity matrix as a network: arrows from pre to post.

    Only connections of at least `minimum` are drawn; line width shows
    strength. If nothing reaches `minimum`, or with minimum=None, the 30
    strongest connections are drawn instead. Groups with no connection drawn
    still appear, unconnected.
    """
    if matrix.empty:
        print("Nothing to plot: these neurons do not connect to each other.")
        return go.Figure()
    between_groups = [
        (pre, post, float(value))
        for pre, row in matrix.iterrows()
        for post, value in row.items()
        if pre != post and value > 0
    ]
    if minimum is not None and not any(value >= minimum for _, _, value in between_groups):
        print(f"No connection between groups reaches {minimum}: showing the strongest instead.")
        minimum = None
    if minimum is None:
        strengths = sorted((value for _, _, value in between_groups), reverse=True)
        minimum = strengths[min(len(strengths), 30) - 1] if strengths else 0.0
    graph = nx.DiGraph()
    graph.add_nodes_from(sorted(set(matrix.index) | set(matrix.columns)))
    for pre, post, value in between_groups:
        if value >= minimum:
            graph.add_edge(pre, post, weight=value)
    title = f"{title} ({graph.number_of_edges()} connections of at least {minimum:.3g})"
    if graph.number_of_edges() == 0:
        print("These groups do not connect to each other at all.")
    layout = nx.spring_layout(graph, weight="weight", seed=1, k=1.5 / np.sqrt(len(graph)))
    strongest = max((data["weight"] for _, _, data in graph.edges(data=True)), default=1.0)

    figure = go.Figure()
    for pre, post, data in graph.edges(data=True):
        (x0, y0), (x1, y1) = layout[pre], layout[post]
        figure.add_annotation(
            x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
            showarrow=True, arrowhead=2, arrowsize=0.7, standoff=12, startstandoff=12,
            arrowwidth=0.5 + 5 * data["weight"] / strongest, arrowcolor="rgba(80,80,80,0.6)",
        )
    figure.add_trace(
        go.Scatter(
            x=[layout[node][0] for node in graph], y=[layout[node][1] for node in graph],
            mode="markers+text", text=list(graph), textposition="top center",
            marker={"size": 18, "color": "#59C3C3", "line": {"color": "white", "width": 1}},
            hoverinfo="text",
        )
    )
    figure.update_layout(
        title=title, showlegend=False, height=600, plot_bgcolor="white",
        xaxis={"visible": False}, yaxis={"visible": False},
    )
    return figure
