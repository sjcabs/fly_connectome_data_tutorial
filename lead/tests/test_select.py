"""Every preset must give a usable selection in every dataset it claims."""

import pytest

from workshoplib import DATASETS, PRESETS, load_meta, select_neurons
from workshoplib.select import MAX_NEURONS


@pytest.fixture(scope="module")
def metas():
    return {dataset: load_meta(dataset) for dataset in DATASETS}


@pytest.mark.parametrize(
    "dataset,preset",
    [(d, p) for p, spec in PRESETS.items() for d in spec["datasets"]],
)
def test_presets_select_neurons(metas, dataset, preset):
    selection = select_neurons(dataset, preset, meta=metas[dataset], verbose=False)
    assert 10 <= len(selection) <= MAX_NEURONS
    assert len(set(selection.ids)) == len(selection)
    assert selection.summary()["neurons"].sum() == len(selection)
    # Every filter of a preset must contribute, or the preset has gone stale.
    for one_filter in PRESETS[preset]["filters"]:
        part = select_neurons(dataset, one_filter, meta=metas[dataset], verbose=False)
        assert len(part) > 0


def test_navigation_matches_in_both_datasets(metas):
    banc = select_neurons("banc_888", "navigation", meta=metas["banc_888"], verbose=False)
    fafb = select_neurons("fafb_783", "navigation", meta=metas["fafb_783"], verbose=False)
    assert set(banc.meta["cell_type"]) == set(fafb.meta["cell_type"])


def test_bad_selections_are_refused(metas):
    meta = metas["fafb_783"]
    with pytest.raises(ValueError, match="needs banc_888"):
        select_neurons("fafb_783", "flight", meta=meta)
    with pytest.raises(ValueError, match="No neurons"):
        select_neurons("fafb_783", {"cell_type": "not_a_real_type"}, meta=meta)
    with pytest.raises(ValueError, match="limit"):
        select_neurons("fafb_783", {"cell_class": "kenyon_cell"}, meta=meta)
    with pytest.raises(ValueError, match="Did you mean"):
        select_neurons("fafb_783", {"cell_typ": "LC4"}, meta=meta)
    with pytest.raises(ValueError, match="Unknown preset"):
        select_neurons("fafb_783", "navigtion", meta=meta)
    with pytest.raises(ValueError, match="Unknown dataset"):
        select_neurons("fafb_784", "navigation")
