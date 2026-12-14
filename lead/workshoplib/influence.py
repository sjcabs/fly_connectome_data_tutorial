"""Influence: how strongly activity in some "seed" neurons reaches every other
neuron, through all paths of any length.

Direct connectivity only sees one synapse ahead. Influence treats the whole
connectome as a linear network: each neuron's activity is the weighted sum of
its inputs' activity, plus a constant drive for the seed neurons. The activity
each neuron settles at is its influence score. Scores span many orders of
magnitude, so we usually look at "adjusted influence" = log(score) + 24.

This follows the method of the ConnectomeInfluenceCalculator used for the BANC
paper (connections of at least 5 synapses, weighted by share of the target's
input, with the network scaled so its largest eigenvalue is 0.99), using SciPy.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow.feather as feather
import pyarrow.parquet as pq
import scipy.sparse as sparse
import scipy.sparse.linalg as sparse_linalg

from .data import fetch

MIN_SYNAPSES = 5        # weaker connections are ignored
LARGEST_EIGENVALUE = 0.99
ADJUST_CONSTANT = 24    # scores below exp(-24) are treated as zero


def adjust(scores):
    """Compress raw influence scores: log(score) + 24, never below zero."""
    floor = np.exp(-ADJUST_CONSTANT)
    return np.log(np.maximum(scores, floor)) + ADJUST_CONSTANT


class InfluenceNetwork:
    """The connectome as a matrix, ready to compute influence from any seeds."""

    def __init__(self, dataset: str):
        self.dataset = dataset
        edges = feather.read_table(
            fetch(dataset, "edgelist"), columns=["pre", "post", "count", "norm"]
        ).to_pandas()
        edges = edges[edges["count"] >= MIN_SYNAPSES]
        self.ids = pd.unique(np.concatenate([edges["post"].to_numpy(), edges["pre"].to_numpy()]))
        self.position = pd.Series(np.arange(len(self.ids)), index=self.ids)
        size = len(self.ids)
        # weights[i, j] = share of neuron i's input that comes from neuron j
        weights = sparse.csr_matrix(
            (
                edges["norm"].to_numpy(),
                (self.position[edges["post"]].to_numpy(), self.position[edges["pre"]].to_numpy()),
            ),
            shape=(size, size),
        )
        largest = sparse_linalg.eigs(weights, k=1, which="LR", return_eigenvectors=False)[0].real
        assert largest > 0, "The connectivity matrix has no positive eigenvalue"
        self.system = sparse.identity(size, format="csr") - weights * (LARGEST_EIGENVALUE / largest)

    def influence(self, seed_ids) -> pd.Series:
        """Raw influence of the seed neurons on every neuron (index = neuron id)."""
        seed_ids = [i for i in map(str, seed_ids) if i in self.position.index]
        if not seed_ids:
            raise ValueError(
                f"None of the seed neurons has a connection of at least {MIN_SYNAPSES} synapses."
            )
        drive = np.zeros(len(self.ids))
        drive[self.position[seed_ids].to_numpy()] = 1
        scores, failed = sparse_linalg.bicgstab(self.system, drive, rtol=1e-12, atol=0, maxiter=5000)
        if failed:
            raise RuntimeError("The influence calculation did not converge.")
        return pd.Series(np.maximum(scores, 0), index=self.ids, name="influence")


def influence_by_group(scores: pd.Series, meta: pd.DataFrame, by: str = "cell_type") -> pd.DataFrame:
    """Summarise influence scores per group of target neurons.

    Returns the mean adjusted influence and the number of neurons per group,
    strongest first. Neurons without a value for `by` are left out.
    """
    table = meta[["id", by]].dropna().merge(
        scores.rename("influence"), left_on="id", right_index=True, how="inner"
    )
    table["adjusted_influence"] = adjust(table["influence"])
    return (
        table.groupby(by)
        .agg(adjusted_influence=("adjusted_influence", "mean"), neurons=("id", "size"))
        .sort_values("adjusted_influence", ascending=False)
    )


def published_influence(selection, direction: str = "from_sensors", by: str = "cell_type") -> pd.DataFrame:
    """Published BANC influence for the selection, from the BANC paper's tables.

    direction="from_sensors": how strongly each kind of sensory neuron
    influences the selected neurons (rows = sensor kinds).
    direction="to_effectors": how strongly the selected neurons influence each
    kind of motor or endocrine output (rows = effector kinds).
    Columns are the selection's groups; values are mean adjusted influence.
    """
    if selection.dataset != "banc_888":
        raise ValueError("Published influence tables exist for banc_888 only.")
    if direction == "from_sensors":
        selected_end, other_end = "target", "source"
    elif direction == "to_effectors":
        selected_end, other_end = "source", "target"
    else:
        raise ValueError("direction must be 'from_sensors' or 'to_effectors'")
    table = pq.read_table(
        fetch(selection.dataset, f"influence_{direction}"),
        filters=[(selected_end, "in", selection.ids)],
    ).to_pandas()
    assert len(table) > 0, "No published influence rows for the selected neurons"
    groups = selection.meta.set_index("id")[by]
    table["group"] = table[selected_end].map(groups).fillna("unknown")
    table["adjusted_influence"] = adjust(table["influence"])
    return table.pivot_table(
        index=other_end, columns="group", values="adjusted_influence", aggfunc="mean"
    )
