"""Export the Platynereis larva connectome into the workshop's table layout.

Source: the Jékely lab compendium for Verasztó et al. (2025) eLife 13:RP97964,
https://github.com/JekelyLab/Platynereis_3D_connectome_2024 (archived at
doi:10.5281/zenodo.10825370), pinned to the commit below. We read
supplements/connectome_graph.rds (the paper's Figure 2 graph: 2,675 nodes,
14,066 directed edges, 26,881 synapses) and supplements/Supplementary_File1.csv
(cell-type names and transmitter phenotypes), and write two small CSVs that
workshoplib.other_species.load_platynereis() reads.

    pip install rdata pandas requests
    python dev/build_platynereis_tables.py
"""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

import pandas as pd
import rdata
import requests

COMMIT = "ab75029040b8dba768d4c2cbdb26423aec59ae4a"
RAW = f"https://raw.githubusercontent.com/JekelyLab/Platynereis_3D_connectome_2024/{COMMIT}/"
OUT = Path(__file__).parent.parent / "lead" / "workshoplib" / "data"

# The compendium's node groups, renamed to the words the fly tables use.
SUPER_CLASS = {
    "Sensory neuron": "sensory",
    "interneuron": "interneuron",
    "motorneuron": "motor",
    "effector": "effector",   # muscles, ciliated cells, glands and other targets
    "fragmentum": "fragment", # skeletons without a cell body
    "other": "other",
}


def fetch(path: str) -> bytes:
    response = requests.get(RAW + path, timeout=120)
    response.raise_for_status()
    return response.content


def main() -> None:
    with tempfile.NamedTemporaryFile(suffix=".rds") as handle:
        handle.write(fetch("supplements/connectome_graph.rds"))
        handle.flush()
        graph = rdata.read_rds(handle.name)
    nodes, links = graph["nodes"], graph["edges"]
    types = pd.read_csv(io.BytesIO(fetch("supplements/Supplementary_File1.csv")))
    types = types.rename(
        columns={
            "CATMAID annotation": "celltype_annotation",
            "name of cell type": "cell_type",
            "Sensory/inter/motor neuron": "cell_class",
            "transmitter phenotype": "transmitter",
        }
    )
    # Some phenotypes carry runs of spaces between markers.
    types["transmitter"] = types["transmitter"].str.split().str.join(" ")

    meta = pd.DataFrame(
        {
            "id": nodes["skids"].astype("int64").to_numpy(),
            "name": nodes["names"].astype(str).to_numpy(),
            "celltype_annotation": nodes["celltype_annotation"].astype(str).to_numpy(),
            "super_class": nodes["group"].map(SUPER_CLASS).to_numpy(),
            "segment": nodes["segment"].astype(str).to_numpy(),
            "side": nodes["side"].astype(str).str.replace("_side", "").to_numpy(),
        }
    )
    meta = meta.merge(
        types[["celltype_annotation", "cell_type", "cell_class", "transmitter"]],
        on="celltype_annotation",
        how="left",
    ).drop(columns="celltype_annotation")
    meta = meta[["id", "name", "cell_type", "cell_class", "super_class", "segment", "side", "transmitter"]]
    assert meta["super_class"].notna().all()

    # visNetwork edges refer to nodes by their row id (1-based).
    skid = dict(zip(nodes["id"].astype(int), meta["id"]))
    edges = pd.DataFrame(
        {
            "pre": links["from"].astype(int).map(skid),
            "post": links["to"].astype(int).map(skid),
            "count": links["weight"].astype(int),
        }
    ).sort_values(["pre", "post"])

    assert len(meta) == 2675 and len(edges) == 14066 and edges["count"].sum() == 26881
    OUT.mkdir(parents=True, exist_ok=True)
    meta.to_csv(OUT / "platynereis_meta.csv", index=False)
    edges.to_csv(OUT / "platynereis_edges.csv", index=False)
    print(meta["super_class"].value_counts().to_string())
    print(f"{len(edges):,} edges, {edges['count'].sum():,} synapses")


if __name__ == "__main__":
    main()
