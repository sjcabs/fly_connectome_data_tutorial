"""Checks of the helper functions that need no downloaded data."""

import numpy as np
import pytest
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


def test_platynereis_tables_match_the_paper():
    meta, edges = other_species.load_platynereis()
    # Verasztó et al. 2025: 2,675 nodes, 14,066 edges, 26,881 synapses.
    assert len(meta) == 2675 and meta["id"].is_unique
    assert len(edges) == 14066 and edges["count"].sum() == 26881
    assert set(edges["pre"]) | set(edges["post"]) <= set(meta["id"])
    assert np.allclose(edges.groupby("post")["norm"].sum(), 1)
    # The eye circuit: photoreceptors drive IN1 interneurons.
    types = meta.set_index("id")["cell_type"]
    prc = edges[edges["pre"].map(types) == "PRC"]
    assert prc.groupby(prc["post"].map(types))["count"].sum().idxmax() == "IN1"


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


def test_committed_notebooks_match_their_source():
    """lead/tutorial*.ipynb must be regenerated whenever dev/tutorial.py changes."""
    import importlib.util
    from pathlib import Path

    import nbformat

    repo = Path(__file__).parent.parent.parent
    spec = importlib.util.spec_from_file_location("make_notebooks", repo / "dev" / "make_notebooks.py")
    make_notebooks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_notebooks)
    for name, keep in [("tutorial.ipynb", False), ("tutorial_solutions.ipynb", True)]:
        committed = nbformat.read(repo / "lead" / name, as_version=4)
        fresh = make_notebooks.build(keep_solutions=keep)
        assert [(c.cell_type, c.source) for c in committed.cells] == [
            (c.cell_type, c.source) for c in fresh.cells
        ], f"{name} is out of date: run dev/make_notebooks.py"


def test_filters_treat_lists_as_exact_names():
    meta = pd.DataFrame({"id": ["1", "2", "3"], "cell_type": ["A+B", "AAB", "A(1)"]})
    from workshoplib.select import apply_filters

    assert apply_filters(meta, [{"cell_type": ["A+B", "A(1)"]}]).tolist() == [True, False, True]
    # A plain string that matches nothing as a pattern is tried as written.
    assert apply_filters(meta, [{"cell_type": "A+B"}]).tolist() == [True, False, False]


def test_empty_matrix_plots_do_not_fail():
    from workshoplib import plotting

    empty = pd.DataFrame()
    plotting.plot_matrix(empty)
    plotting.plot_graph(empty)


def test_group_matrix_counts_input_of_neurons_without_selected_partners():
    # Type Y has two neurons with 100 inputs each, but only one of them hears
    # from the selected type X. The share must be over all 200 inputs.
    meta = pd.DataFrame({"id": list("abcd"), "cell_type": ["X", "Z", "Y", "Y"]})
    edges = pd.DataFrame(
        {
            "pre": ["a", "b"],
            "post": ["c", "d"],
            "count": [10, 50],
            "post_total": [100, 100],
            "pre_selected": [True, False],
            "post_selected": [True, True],
        }
    )
    matrix = connectivity.group_matrix(edges, meta)
    assert matrix.loc["X", "Y"] == 10 / 200


def test_detection_score_counts_found_missed_and_invented():
    from workshoplib import detect

    painted = np.zeros((1, 40, 40), dtype=bool)
    painted[0, 5:9, 5:9] = True      # found
    painted[0, 20:24, 20:24] = True  # missed
    predicted = np.zeros_like(painted)
    predicted[0, 5:9, 6:10] = True   # one pixel off: still a match
    predicted[0, 30:34, 5:9] = True  # invented
    score = detect.score(predicted, painted)
    assert (score["found"], score["missed"], score["invented"]) == (1, 1, 1)
    assert score["F1"] == 0.5


def test_painter_returns_what_it_was_given():
    pytest.importorskip("anywidget")
    from workshoplib.paint import Painter

    em = np.zeros((2, 6, 8), dtype=np.uint8)
    start = np.zeros(em.shape, dtype=bool)
    start[1, 2:4, 3] = True
    painter = Painter(em, labels=start, region=np.ones(em.shape, dtype=bool))
    assert painter.labels.shape == (2, 6, 8)
    assert len(painter.region) == em.size
    assert (painter.labels == start).all()
    # What the browser sends back arrives as a memoryview.
    painter.set_state({"mask": memoryview(np.ones(em.size, dtype=np.uint8).tobytes())})
    assert painter.labels.all()
