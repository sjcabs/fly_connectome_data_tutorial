"""Machine-learning predictions about each neuron, made from the EM images.

Three kinds are used in the workshop:
- which fast-acting transmitter a neuron releases, predicted from the look of
  its synapses (Eckstein et al. 2024, Cell);
- how many dense core vesicles (DCVs) it holds, which carry neuropeptides and
  monoamines, detected by a neural network in the EM images;
- mitochondria (added when their tables are published).

A prediction is not a measurement: each has an error rate, and some are wrong
in systematic ways. Always check a prediction against what is known.
"""

from __future__ import annotations

import pandas as pd

from .data import fetch_bundle, fetch_dcv_table

DCV_COLUMNS = [
    "dcv_count", "dcv_density", "dcv_rich", "soma_np_share", "known_peptides",
    "cell_volume", "cable_length_um",
]


def load_predictions(selection) -> pd.DataFrame:
    """One row per selected neuron, with its predictions.

    Columns: id, cell_type, neurotransmitter_predicted, neurotransmitter_score
    (0 to 1, the share of the neuron's synapses that agree), dcv_count,
    dcv_density (share of the cell's volume taken up by DCVs), dcv_rich (True
    if the cell type passes the DCV-rich threshold), soma_np_share (share of
    its DCVs that look neuropeptidergic) and known_peptides (peptides reported
    for the cell type in the literature).
    """
    path = fetch_bundle(f"predictions/{selection.dataset}_predictions.parquet")
    if path is not None:
        table = pd.read_parquet(path)
    else:
        # No prepared file: transmitters come from the metadata, and DCVs from
        # the published per-neuron table (downloaded once, about 40 MB).
        dcv = pd.read_csv(
            fetch_dcv_table(selection.dataset),
            dtype={"root_id": str, "nucleus_id": str},
            usecols=["root_id"] + DCV_COLUMNS,
        ).rename(columns={"root_id": "id"})
        assert dcv["id"].is_unique, "The DCV table repeats neurons"
        table = selection.meta[
            ["id", "neurotransmitter_predicted", "neurotransmitter_score"]
        ].merge(dcv, on="id", how="left")
        table["neurotransmitter_score"] = pd.to_numeric(
            table["neurotransmitter_score"], errors="coerce"
        )
    chosen = selection.meta[["id", "cell_type"]].merge(table, on="id", how="left")
    assert len(chosen) == len(selection), "Predictions repeat or drop neurons"
    return chosen


def transmitter_by_type(predictions: pd.DataFrame) -> pd.DataFrame:
    """For each cell type: how many of its neurons get each predicted transmitter.

    Neurons of one cell type should share a transmitter, so a type split
    between two transmitters is a sign that a prediction is uncertain.
    """
    return (
        predictions.pivot_table(
            index="cell_type",
            columns="neurotransmitter_predicted",
            values="id",
            aggfunc="count",
            fill_value=0,
        )
        .rename_axis(columns=None)
    )
