"""Direct connectivity: who the selected neurons talk to, and how strongly.

An edgelist has one row per connected pair of neurons: the presynaptic neuron
(`pre`), the postsynaptic neuron (`post`), and the number of synapses between
them (`count`). A raw count is hard to compare between neurons of different
sizes, so we also use `norm`: the count divided by all the input synapses the
postsynaptic neuron receives (`post_total`). A `norm` of 0.05 means "this
partner provides 5% of the target's input".
"""

from __future__ import annotations

import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.feather as feather

from .data import fetch

# The column holding the postsynaptic neuron's total input differs by dataset.
POST_TOTAL_COLUMN = {"banc_888": "post_count", "fafb_783": "total_input"}


def load_edges(selection) -> pd.DataFrame:
    """Every connection into or out of the selected neurons.

    Returns the columns pre, post, count, norm and post_total, plus two
    True/False columns saying whether each end is in the selection.
    """
    table = feather.read_table(
        fetch(selection.dataset, "edgelist"),
        columns=["pre", "post", "count", "norm", POST_TOTAL_COLUMN[selection.dataset]],
    )
    ids = pa.array(selection.ids, pa.string())
    pre_selected = pc.is_in(table["pre"], value_set=ids)
    post_selected = pc.is_in(table["post"], value_set=ids)
    edges = table.filter(pc.or_(pre_selected, post_selected)).to_pandas()
    edges = edges.rename(columns={POST_TOTAL_COLUMN[selection.dataset]: "post_total"})
    selected = set(selection.ids)
    edges["pre_selected"] = edges["pre"].isin(selected)
    edges["post_selected"] = edges["post"].isin(selected)
    assert len(edges) > 0, "The selected neurons have no connections in the edgelist"
    return edges


def annotate_edges(edges: pd.DataFrame, meta: pd.DataFrame, columns=("cell_type",)) -> pd.DataFrame:
    """Add metadata of both partners, as pre_<column> and post_<column>.

    `meta` must be the full metadata table (load_meta), because partners are
    usually outside the selection. Partners without an entry get "unknown".
    """
    lookup = meta.set_index("id")[list(columns)]
    annotated = edges.copy()
    for end in ("pre", "post"):
        joined = lookup.reindex(annotated[end]).reset_index(drop=True)
        for column in columns:
            annotated[f"{end}_{column}"] = joined[column].fillna("unknown").to_numpy()
    return annotated


def group_matrix(
    edges: pd.DataFrame,
    meta: pd.DataFrame,
    by: str = "cell_type",
    within_selection: bool = True,
    normalise: bool = True,
) -> pd.DataFrame:
    """Connectivity between groups of neurons (rows = pre, columns = post).

    With normalise=True each value is the share of the postsynaptic group's
    total input that comes from the presynaptic group. Otherwise it is the
    number of synapses.
    """
    # Total input of each postsynaptic group = the sum, over ALL its neurons
    # that receive any input, of each neuron's total input. This is taken from
    # the unfiltered edges: counting only neurons that happen to receive a
    # connection from within the selection would overstate the shares.
    posts = edges[edges["post_selected"]] if within_selection else edges
    post_neurons = annotate_edges(posts.drop_duplicates("post"), meta, columns=(by,))
    group_input = post_neurons.groupby(f"post_{by}")["post_total"].sum()

    if within_selection:
        edges = edges[edges["pre_selected"] & edges["post_selected"]]
    annotated = annotate_edges(edges, meta, columns=(by,))
    counts = annotated.pivot_table(
        index=f"pre_{by}", columns=f"post_{by}", values="count", aggfunc="sum", fill_value=0
    )
    if not normalise or counts.empty:
        return counts
    assert (group_input.reindex(counts.columns) > 0).all(), "A group has no input"
    return counts.div(group_input.reindex(counts.columns), axis="columns")


def top_partners(
    edges: pd.DataFrame,
    meta: pd.DataFrame,
    direction: str = "inputs",
    by: str = "cell_type",
    how_many: int = 15,
) -> pd.DataFrame:
    """The strongest partner groups outside the selection.

    direction="inputs" lists who drives the selection; "outputs" lists whom the
    selection drives. `share` is the fraction of all such synapses.
    """
    if direction == "inputs":
        outside = edges[edges["post_selected"] & ~edges["pre_selected"]]
        partner_end = "pre"
    elif direction == "outputs":
        outside = edges[edges["pre_selected"] & ~edges["post_selected"]]
        partner_end = "post"
    else:
        raise ValueError("direction must be 'inputs' or 'outputs'")
    annotated = annotate_edges(outside, meta, columns=(by,))
    grouped = annotated.groupby(f"{partner_end}_{by}").agg(
        synapses=("count", "sum"), partner_neurons=(partner_end, "nunique")
    )
    grouped["share"] = grouped["synapses"] / grouped["synapses"].sum()
    return grouped.sort_values("synapses", ascending=False).head(how_many)
