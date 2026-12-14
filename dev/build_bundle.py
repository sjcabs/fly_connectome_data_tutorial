"""Build the workshop data bundle: the small, derived files the lead notebook
reads for its preset selections.

The full metadata and connectivity tables are read directly from the public
bucket by `workshoplib.fetch`. This script makes the extra files that would be
too slow to assemble live in class, one set per dataset and preset.

    cd lead
    pixi run python ../dev/build_bundle.py skeletons --out /path/to/bundle

Steps (run one or several):
    skeletons   downsampled, compartment-labelled skeletons as one parquet
                file per dataset and preset
    synapses    every synapse made or received by a preset neuron, as one
                parquet file per dataset and preset (scans the full synapse
                tables on the bucket: about 22 GB of reads)
    predictions per-neuron machine-learning predictions for every neuron of
                each dataset: transmitter and dense core vesicles (DCVs);
                mitochondria are added when their tables are published
"""

from __future__ import annotations

import argparse
import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import navis
import pandas as pd
import requests

from workshoplib import DATASETS, PRESETS, select_neurons
from workshoplib.data import BUCKET_URL
from workshoplib.morphology import SKELETON_URLS, SWC_COLUMNS

# Keep every 10th node between branch points. Branch points, tips and the root
# are always kept, so the shape and the cable length barely change.
DOWNSAMPLING_FACTOR = 10


def download_skeleton(dataset: str, neuron_id: str) -> pd.DataFrame | None:
    """Fetch one SWC file as a node table, or None if the bucket has no file."""
    url = f"{BUCKET_URL}/{SKELETON_URLS[dataset].format(id=neuron_id)}"
    response = requests.get(url, timeout=120)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    nodes = pd.read_csv(
        io.StringIO(response.text),
        sep=r"\s+",
        comment="#",
        header=None,
        names=SWC_COLUMNS,
    )
    return nodes


def downsample(nodes: pd.DataFrame, neuron_id: str) -> pd.DataFrame:
    """Thin a skeleton while keeping its compartment labels."""
    neuron = navis.TreeNeuron(nodes, id=neuron_id)
    thinned = navis.downsample_neuron(neuron, DOWNSAMPLING_FACTOR)
    table = thinned.nodes[SWC_COLUMNS].copy()
    table.insert(0, "id", neuron_id)
    return table


def build_skeletons(out_folder: Path) -> None:
    folder = out_folder / "skeletons"
    folder.mkdir(parents=True, exist_ok=True)
    report = []
    for dataset in DATASETS:
        for preset, spec in PRESETS.items():
            if dataset not in spec["datasets"]:
                continue
            target = folder / f"{dataset}_{preset}.parquet"
            if target.exists():
                continue
            selection = select_neurons(dataset, preset, verbose=False)

            def one(neuron_id: str) -> pd.DataFrame | None:
                nodes = download_skeleton(dataset, neuron_id)
                return None if nodes is None else downsample(nodes, neuron_id)

            with ThreadPoolExecutor(max_workers=16) as pool:
                tables = list(pool.map(one, selection.ids))
            found = [table for table in tables if table is not None]
            assert found, f"No skeletons at all for {dataset} {preset}"
            skeletons = pd.concat(found, ignore_index=True)
            skeletons = skeletons.astype(
                {"node_id": "int32", "parent_id": "int32", "label": "int8",
                 "x": "float32", "y": "float32", "z": "float32", "radius": "float32"}
            )
            skeletons.to_parquet(target, index=False, compression="zstd")
            report.append(
                {"dataset": dataset, "preset": preset, "neurons": len(selection),
                 "with_skeleton": len(found), "nodes": len(skeletons),
                 "megabytes": round(target.stat().st_size / 1e6, 1)}
            )
            print(report[-1], flush=True)
    if report:
        pd.DataFrame(report).to_csv(folder / "build_report.csv", index=False)


# The full synapse tables, and how their columns map onto one shared layout.
SYNAPSE_TABLES = {
    "banc_888": {
        "path": "banc_888/banc_888_synapses_v3_enriched.parquet",
        "columns": {
            "pre_root_id": "pre", "post_root_id": "post",
            "X": "x", "Y": "y", "Z": "z",
            "neuropil": "neuropil", "syn_top_nt": "syn_top_nt",
            "pre_label": "pre_label", "post_label": "post_label",
        },
    },
    "fafb_783": {
        "path": "fafb_783/fafb_783_synapses.parquet",
        "columns": {
            "pre": "pre", "post": "post",
            "x": "x", "y": "y", "z": "z",
            "neuropil": "neuropil", "syn_top_nt": "syn_top_nt",
            "pre_label": "pre_label", "post_label": "post_label",
        },
    },
}
# BANC synapse positions are stored in voxels of 16 x 16 x 45 nm; FAFB positions
# are already in nanometres. The bundle uses nanometres for both.
SYNAPSE_VOXEL_NM = {"banc_888": (16, 16, 45), "fafb_783": (1, 1, 1)}


def tidy_synapses(dataset: str, synapses: pd.DataFrame) -> pd.DataFrame:
    """Give both datasets the same units and compartment names."""
    synapses = synapses.copy()
    for axis, scale in zip("xyz", SYNAPSE_VOXEL_NM[dataset]):
        synapses[axis] = (synapses[axis] * scale).astype("int32")
    for column in ("pre_label", "post_label"):
        synapses[column] = (
            synapses[column].fillna("unknown").str.replace(r"[._]", " ", regex=True)
        )
    synapses[["pre", "post"]] = synapses[["pre", "post"]].astype(str)
    return synapses
BUCKET_NAME = BUCKET_URL.split("storage.googleapis.com/")[1]


def build_synapses(out_folder: Path) -> None:
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.fs as pafs
    import pyarrow.parquet as pq

    folder = out_folder / "synapses"
    folder.mkdir(parents=True, exist_ok=True)
    bucket = pafs.GcsFileSystem(anonymous=True)
    report = []
    for dataset, table_spec in SYNAPSE_TABLES.items():
        selections = {
            preset: select_neurons(dataset, preset, verbose=False)
            for preset, spec in PRESETS.items()
            if dataset in spec["datasets"]
        }
        if all((folder / f"{dataset}_{p}.parquet").exists() for p in selections):
            continue
        wanted_ids = pa.array(
            sorted({i for sel in selections.values() for i in sel.ids}), pa.string()
        )
        columns = table_spec["columns"]
        pre_column, post_column = list(columns)[0], list(columns)[1]
        source = pq.ParquetFile(bucket.open_input_file(f"{BUCKET_NAME}/{table_spec['path']}"))
        kept = []
        # The tables are not sorted by neuron, so every row group is read, but
        # only the columns we keep.
        for group in range(source.metadata.num_row_groups):
            chunk = source.read_row_group(group, columns=list(columns))
            is_pre = pc.is_in(chunk[pre_column].cast(pa.string()), value_set=wanted_ids)
            is_post = pc.is_in(chunk[post_column].cast(pa.string()), value_set=wanted_ids)
            kept.append(chunk.filter(pc.or_(is_pre, is_post)))
            if group % 100 == 0:
                print(dataset, "row group", group, "of", source.metadata.num_row_groups, flush=True)
        synapses = pa.concat_tables(kept).to_pandas().rename(columns=columns)
        synapses = tidy_synapses(dataset, synapses)
        for preset, selection in selections.items():
            ids = set(selection.ids)
            part = synapses[synapses["pre"].isin(ids) | synapses["post"].isin(ids)]
            assert len(part) > 0, f"No synapses for {dataset} {preset}"
            target = folder / f"{dataset}_{preset}.parquet"
            part.to_parquet(target, index=False, compression="zstd")
            report.append(
                {"dataset": dataset, "preset": preset, "synapses": len(part),
                 "megabytes": round(target.stat().st_size / 1e6, 1)}
            )
            print(report[-1], flush=True)
    if report:
        pd.DataFrame(report).to_csv(folder / "build_report.csv", index=False)


# Per-neuron DCV tables: Supplemental Data 1 (BANC) and 2 (FAFB) of the DCV
# deposit on Harvard Dataverse, doi:10.7910/DVN/AJTJKJ, version 1.0.
DATAVERSE_FILE_URL = "https://dataverse.harvard.edu/api/access/datafile/{file_id}?format=original"
DCV_TABLES = {"banc_888": 14498678, "fafb_783": 14498679}
DCV_COLUMNS = [
    "dcv_count", "dcv_density", "dcv_rich", "soma_np_share", "known_peptides",
    "cell_volume", "cable_length_um",
]


def build_predictions(out_folder: Path) -> None:
    from workshoplib import load_meta

    folder = out_folder / "predictions"
    folder.mkdir(parents=True, exist_ok=True)
    for dataset, file_id in DCV_TABLES.items():
        meta = load_meta(dataset)
        response = requests.get(DATAVERSE_FILE_URL.format(file_id=file_id), timeout=600)
        response.raise_for_status()
        dcv = pd.read_csv(
            io.BytesIO(response.content), dtype={"root_id": str, "nucleus_id": str}
        )
        assert dcv["root_id"].is_unique, f"{dataset} DCV table repeats neurons"
        table = meta[["id", "neurotransmitter_predicted", "neurotransmitter_score"]].merge(
            dcv[["root_id"] + DCV_COLUMNS], left_on="id", right_on="root_id", how="left"
        ).drop(columns="root_id")
        matched = table["dcv_count"].notna().mean()
        assert matched > 0.9, f"Only {matched:.0%} of {dataset} neurons have a DCV row"
        table["neurotransmitter_score"] = pd.to_numeric(
            table["neurotransmitter_score"], errors="coerce"
        )
        table["dcv_rich"] = table["dcv_rich"].astype("boolean")
        # Mitochondria are not included yet. Per-neuron counts need the tables
        # that assign each mitochondrion to its host neuron
        # (banc_mito_hosts_v888.parquet, fafb_783_mito_table_all.parquet),
        # which are in the next version of the DCV deposit. The published BANC
        # table assigns by centroid, which is wrong for most mitochondria.
        target = folder / f"{dataset}_predictions.parquet"
        table.to_parquet(target, index=False, compression="zstd")
        print(dataset, len(table), f"{matched:.1%} with DCV row",
              round(target.stat().st_size / 1e6, 1), "MB", flush=True)


STEPS = {
    "skeletons": build_skeletons,
    "synapses": build_synapses,
    "predictions": build_predictions,
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("steps", nargs="+", choices=list(STEPS))
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    for step in arguments.steps:
        STEPS[step](arguments.out)
