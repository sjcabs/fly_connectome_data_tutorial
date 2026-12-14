"""Checks of the helper functions that need no downloaded data."""

import numpy as np
import pandas as pd

from workshoplib import connectivity, influence, other_species


def test_celegans_tables_are_consistent():
    meta, edges = other_species.load_celegans()
    assert meta["id"].is_unique
    assert set(edges["pre"]) | set(edges["post"]) <= set(meta["id"])
    # Each cell's inputs must sum to its total, and its shares to one.
    assert np.allclose(edges.groupby("post")["norm"].sum(), 1)
    # A textbook connection: the command interneuron AVAL drives VA motor neurons.
    pairs = edges.set_index(["pre", "post"])["count"]
    assert pairs.get(("AVAL", "VA8"), 0) > 0
    assert ("VA8", "AVAL") not in pairs.index


def test_group_matrix_normalises_by_group_input():
    meta = pd.DataFrame({"id": list("abcd"), "cell_type": ["X", "X", "Y", "Y"]})
    edges = pd.DataFrame(
        {
            "pre": ["a", "b", "a"],
            "post": ["c", "c", "d"],
            "count": [10, 30, 20],
            "post_total": [100, 100, 100],
            "pre_selected": True,
            "post_selected": True,
        }
    )
    matrix = connectivity.group_matrix(edges, meta)
    # 60 synapses from X onto Y; Y's two neurons receive 200 synapses in all.
    assert matrix.loc["X", "Y"] == 60 / 200


def test_adjusted_influence_is_floored_at_zero():
    adjusted = influence.adjust(np.array([0.0, np.exp(-24), 1.0]))
    assert np.allclose(adjusted, [0, 0, 24])
