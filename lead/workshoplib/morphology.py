"""Neuron skeletons: load them for a selection and measure their compartments.

A skeleton is a tree of points ("nodes") tracing a neuron's branches. Each node
has a position in nanometres, a radius, a parent node, and a label saying which
compartment of the neuron it belongs to.
"""

from __future__ import annotations

import io

import navis
import pandas as pd
import requests

from .data import BUCKET_URL, data_dir, fetch_bundle

SWC_COLUMNS = ["node_id", "label", "x", "y", "z", "radius", "parent_id"]

# Where each dataset keeps its skeletons, relative to the bucket's
# compiled_data folder. These files carry a compartment label per node.
SKELETON_URLS = {
    "banc_888": "banc_888/banc_banc_space_split_swc/{id}_split.swc",
    "fafb_783": "fafb_783/fafb_fafb_space_swc/{id}.swc",
}

# The meaning of the label column (the FlyWire / hemibrain convention).
COMPARTMENTS = {
    0: "unknown",
    2: "axon",
    3: "dendrite",
    4: "primary dendrite",
    7: "primary neurite",
}
COMPARTMENT_COLOURS = {
    "axon": "#EF6F6C",
    "dendrite": "#59C3C3",
    "primary dendrite": "#8FB339",
    "primary neurite": "#7D7C84",
    "unknown": "#C9C9C9",
}

# Without a prepared file, skeletons are downloaded one by one from the public
# bucket, so only this many are fetched (spread across the cell types).
MAX_LIVE_SKELETONS = 30
# Downloaded skeletons are thinned to every 10th node between branch points
# (branch points, tips and the root are kept), which barely changes their
# shape or length and keeps plots fast.
DOWNSAMPLING_FACTOR = 10


def read_swc(dataset: str, neuron_id: str) -> pd.DataFrame | None:
    """Download one skeleton as a node table, or None if there is no file."""
    url = f"{BUCKET_URL}/{SKELETON_URLS[dataset].format(id=neuron_id)}"
    response = requests.get(url, timeout=120)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    nodes = pd.read_csv(
        io.StringIO(response.text), sep=r"\s+", comment="#", header=None,
        names=SWC_COLUMNS,
    )
    nodes.insert(0, "id", neuron_id)
    return nodes


def spread_across_types(meta: pd.DataFrame, how_many: int) -> list[str]:
    """Pick `how_many` neuron ids, taking turns between cell types."""
    rank_within_type = meta.groupby("cell_type", dropna=False).cumcount()
    ordered = meta.assign(rank=rank_within_type).sort_values(["rank", "cell_type"])
    return ordered["id"].head(how_many).tolist()


def downsample(nodes: pd.DataFrame) -> pd.DataFrame:
    """Thin one neuron's skeleton while keeping its compartment labels."""
    neuron_id = nodes["id"].iat[0]
    neuron = navis.TreeNeuron(nodes[SWC_COLUMNS].reset_index(drop=True), id=neuron_id)
    thinned = navis.downsample_neuron(neuron, DOWNSAMPLING_FACTOR)
    table = thinned.nodes[SWC_COLUMNS].copy()
    table.insert(0, "id", neuron_id)
    return table


def load_skeleton_nodes(selection) -> pd.DataFrame:
    """One table of skeleton nodes for the selection (column `id` = neuron).

    Uses the prepared file for a preset when there is one. Otherwise it
    downloads skeletons from the public bucket, at most MAX_LIVE_SKELETONS of
    them, and keeps them on disk so the next run is instant.
    """
    if selection.name != "custom":
        path = fetch_bundle(f"skeletons/{selection.dataset}_{selection.name}.parquet")
        if path is not None:
            return pd.read_parquet(path)

    ids = selection.ids
    if len(ids) > MAX_LIVE_SKELETONS:
        ids = spread_across_types(selection.meta, MAX_LIVE_SKELETONS)
        print(
            f"Using {len(ids)} of {len(selection)} skeletons, "
            "spread across the cell types."
        )
    cache_folder = data_dir() / selection.dataset / "skeletons"
    cache_folder.mkdir(parents=True, exist_ok=True)
    tables = []
    for neuron_id in ids:
        cached = cache_folder / f"{neuron_id}.parquet"
        if cached.exists():
            tables.append(pd.read_parquet(cached))
            continue
        nodes = read_swc(selection.dataset, neuron_id)
        if nodes is None:
            continue
        nodes = downsample(nodes)
        # Write under a temporary name first, so an interrupted run never
        # leaves a broken file that later runs would reuse.
        partial = cached.with_suffix(".partial")
        nodes.to_parquet(partial, index=False)
        partial.rename(cached)
        tables.append(nodes)
    if not tables:
        raise FileNotFoundError(
            f"None of these {selection.dataset} neurons has a skeleton file."
        )
    return pd.concat(tables, ignore_index=True)


def load_skeletons(selection, nodes: pd.DataFrame | None = None) -> navis.NeuronList:
    """The selection's skeletons as navis neurons, named by cell type."""
    if nodes is None:
        nodes = load_skeleton_nodes(selection)
    cell_types = selection.meta.set_index("id")["cell_type"]
    neurons = []
    for neuron_id, table in nodes.groupby("id", sort=False):
        neuron = navis.TreeNeuron(
            table[SWC_COLUMNS].reset_index(drop=True), id=neuron_id, units="1 nm"
        )
        neuron.name = str(cell_types.get(neuron_id, "unknown"))
        neurons.append(neuron)
    return navis.NeuronList(neurons)


def compartment_cable(nodes: pd.DataFrame) -> pd.DataFrame:
    """Cable length (micrometres) of each compartment of each neuron.

    The length of a node is the distance to its parent; it is counted towards
    the node's own compartment.
    """
    parents = nodes[["id", "node_id", "x", "y", "z"]].rename(
        columns={"node_id": "parent_id", "x": "px", "y": "py", "z": "pz"}
    )
    joined = nodes.merge(parents, on=["id", "parent_id"], how="left")
    # Root nodes have no parent, so their length is zero. Anything else without
    # a parent would mean a broken skeleton.
    orphans = joined["px"].isna() & (joined["parent_id"] >= 0)
    assert not orphans.any(), "Some skeleton nodes point to a missing parent"
    length_nm = (
        (joined["x"] - joined["px"]) ** 2
        + (joined["y"] - joined["py"]) ** 2
        + (joined["z"] - joined["pz"]) ** 2
    ) ** 0.5
    joined["length_um"] = length_nm.fillna(0) / 1000
    joined["compartment"] = joined["label"].map(COMPARTMENTS).fillna("unknown")
    return (
        joined.pivot_table(
            index="id", columns="compartment", values="length_um", aggfunc="sum"
        )
        # Every compartment gets a column, even one that no neuron here has.
        .reindex(columns=sorted(set(COMPARTMENTS.values())), fill_value=0)
        .fillna(0)
        .round(1)
    )


def load_synapses(selection) -> pd.DataFrame | None:
    """Every synapse made or received by the selected neurons, if prepared.

    Columns: pre, post (neuron ids), x, y, z (nanometres), neuropil (brain
    region), syn_top_nt (transmitter predicted for this one synapse), and
    pre_label / post_label (the compartment of each neuron at the synapse).

    The full synapse tables are 2 to 20 GB and are not sorted by neuron, so
    they cannot be queried quickly. This function reads a prepared extract for
    a preset. When there is none it explains why and returns None.
    """
    path = None
    if selection.name != "custom":
        path = fetch_bundle(f"synapses/{selection.dataset}_{selection.name}.parquet")
    if path is None:
        print(
            "No prepared synapse table for this selection. The full tables are "
            "2 to 20 GB; the reference tutorial shows how to query them."
        )
        return None
    return pd.read_parquet(path)


def synapse_compartments(selection, synapses: pd.DataFrame) -> pd.DataFrame:
    """Per cell type: where its output and input synapses sit.

    Returns the share of outputs that are on the axon and the share of inputs
    that are on dendrites. A well-polarised neuron scores high on both.
    """
    cell_types = selection.meta.set_index("id")["cell_type"]
    outputs = synapses[synapses["pre"].isin(cell_types.index)]
    inputs = synapses[synapses["post"].isin(cell_types.index)]
    outputs = outputs[outputs["pre_label"] != "unknown"]
    inputs = inputs[inputs["post_label"] != "unknown"]
    table = pd.DataFrame(
        {
            "outputs": outputs.groupby(outputs["pre"].map(cell_types)).size(),
            "outputs_on_axon": outputs.groupby(outputs["pre"].map(cell_types))["pre_label"]
            .apply(lambda labels: (labels == "axon").mean()),
            "inputs": inputs.groupby(inputs["post"].map(cell_types)).size(),
            "inputs_on_dendrite": inputs.groupby(inputs["post"].map(cell_types))["post_label"]
            .apply(lambda labels: labels.isin(["dendrite", "primary dendrite"]).mean()),
        }
    )
    return table.round(3)
