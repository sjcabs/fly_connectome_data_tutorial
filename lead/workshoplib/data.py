"""Where the workshop data lives, and how to get it onto this machine.

Every file is fetched once from a public Google Cloud Storage bucket (no login
needed) and kept in a local folder, so the notebook reads from disk after the
first run. Set the environment variable WORKSHOP_DATA_DIR to move that folder.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import requests
from tqdm.auto import tqdm

BUCKET_URL = (
    "https://storage.googleapis.com/"
    "lee-lab_brain-and-nerve-cord-fly-connectome/compiled_data"
)

# One entry per dataset the lead notebook offers. `id_column` is the neuron
# identifier in the metadata table; `files` maps a short name to a file in the
# bucket folder for that dataset.
DATASETS: dict[str, dict] = {
    "banc_888": {
        "label": "BANC v888 (female brain and nerve cord)",
        "id_column": "banc_888_id",
        "files": {
            "meta": "banc_888_meta.feather",
            "edgelist": "banc_888_edgelist_simple_v3.feather",
            "edgelist_split": "banc_888_edgelist_split_v3.feather",
            "influence_from_sensors": "influence/influence_sensory_subclass_to_all.parquet",
            "influence_to_effectors": "influence/influence_all_to_effector_subclass.parquet",
        },
    },
    "fafb_783": {
        "label": "FAFB / FlyWire v783 (female brain)",
        "id_column": "fafb_783_id",
        "files": {
            "meta": "fafb_783_meta.feather",
            "edgelist": "fafb_783_simple_edgelist.feather",
            "edgelist_split": "fafb_783_split_edgelist.feather",
        },
    },
}


# The bundle: optional prepared files for the preset selections (skeletons,
# synapses, per-neuron predictions), built by dev/build_bundle.py. It has no
# fixed public home yet. Set WORKSHOP_BUNDLE_URL to the folder that holds it;
# without it the notebook reads the original sources instead (slower, and
# without the synapse tables).
BUNDLE_URL = os.environ.get("WORKSHOP_BUNDLE_URL", "").rstrip("/")
if BUNDLE_URL.startswith("gs://"):
    # A public bucket folder can be read over https without a login.
    BUNDLE_URL = "https://storage.googleapis.com/" + BUNDLE_URL[len("gs://"):]
_warned_about_bundle = False

# Per-neuron dense core vesicle tables: Supplemental Data 1 (BANC) and 2 (FAFB)
# of the DCV deposit on Harvard Dataverse, doi:10.7910/DVN/AJTJKJ, version 1.0.
DATAVERSE_FILE_URL = "https://dataverse.harvard.edu/api/access/datafile/{file_id}?format=original"
DCV_TABLE_FILE_IDS = {"banc_888": 14498678, "fafb_783": 14498679}


def download(url: str, local_path: Path, progress_bar: bool = True) -> Path:
    """Download `url` to `local_path` unless the file is already there.

    A download is written to a temporary name and renamed when complete, so an
    interrupted download never leaves a broken file behind.
    """
    if local_path.exists():
        return local_path
    local_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = local_path.parent / (local_path.name + ".part")
    with requests.get(url, stream=True, timeout=60) as response:
        if response.status_code == 404:
            raise FileNotFoundError(f"Nothing to download at {url}")
        response.raise_for_status()
        # The size is only checked for plain responses: for a compressed one
        # the announced length is not the length of the file.
        compressed = response.headers.get("content-encoding", "identity") != "identity"
        total_bytes = 0 if compressed else int(response.headers.get("content-length", 0))
        with open(partial_path, "wb") as handle, tqdm(
            total=total_bytes, unit="B", unit_scale=True, desc=local_path.name,
            disable=not progress_bar,
        ) as progress:
            for chunk in response.iter_content(chunk_size=1 << 20):
                handle.write(chunk)
                progress.update(len(chunk))
    downloaded_bytes = partial_path.stat().st_size
    if total_bytes and downloaded_bytes != total_bytes:
        partial_path.unlink()
        raise IOError(
            f"Download of {local_path.name} stopped early "
            f"({downloaded_bytes} of {total_bytes} bytes). Run the cell again."
        )
    partial_path.rename(local_path)
    return local_path


def fetch_bundle(relative_path: str) -> Path | None:
    """Local path of one bundle file, e.g. "skeletons/banc_888_navigation.parquet".

    Returns None when the file is not on this machine and no bundle location is
    set, so that callers can fall back to the original sources.
    """
    local_path = data_dir() / "bundle" / relative_path
    if local_path.exists():
        return local_path
    if not BUNDLE_URL:
        return None
    try:
        return download(f"{BUNDLE_URL}/{relative_path}", local_path)
    except (FileNotFoundError, requests.RequestException) as problem:
        global _warned_about_bundle
        if not _warned_about_bundle:
            print(
                f"Could not read {relative_path} from WORKSHOP_BUNDLE_URL "
                f"({problem}). Using the original sources instead."
            )
            _warned_about_bundle = True
        return None


def fetch_dcv_table(dataset: str) -> Path:
    """Local path of the published per-neuron DCV table for one dataset."""
    check_dataset(dataset)
    return download(
        DATAVERSE_FILE_URL.format(file_id=DCV_TABLE_FILE_IDS[dataset]),
        data_dir() / dataset / f"{dataset}_neuron_dcv.csv",
    )


def check_dataset(dataset: str) -> dict:
    """Return the registry entry for `dataset`, or explain which names exist."""
    if dataset not in DATASETS:
        raise ValueError(
            f"Unknown dataset {dataset!r}. Choose one of: {', '.join(DATASETS)}."
        )
    return DATASETS[dataset]


def data_dir() -> Path:
    """Folder that holds the downloaded workshop data (created if missing)."""
    folder = Path(
        os.environ.get("WORKSHOP_DATA_DIR", Path.home() / "sjcabs_connectome_data")
    )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def fetch(dataset: str, what: str = "meta") -> Path:
    """Return the local path of one data file, downloading it if it is missing.

    """
    entry = check_dataset(dataset)
    if what not in entry["files"]:
        raise ValueError(
            f"{dataset} has no file called {what!r}. "
            f"Choose one of: {', '.join(entry['files'])}."
        )
    file_name = entry["files"][what]
    return download(
        f"{BUCKET_URL}/{dataset}/{file_name}", data_dir() / dataset / file_name
    )


def load_meta(dataset: str) -> pd.DataFrame:
    """Load the metadata table: one row per neuron, one column per annotation.

    The dataset's own identifier column is copied to a column called `id`, so
    the same code works for every dataset.
    """
    entry = check_dataset(dataset)
    meta = pd.read_feather(fetch(dataset, "meta"))
    meta["id"] = meta[entry["id_column"]].astype(str)
    assert meta["id"].is_unique, f"{dataset} metadata has repeated neuron ids"
    return meta


def main(arguments: list[str]) -> None:
    """`python -m workshoplib.data [what ...]`: download files for all datasets."""
    requested = arguments or ["meta"]
    for dataset in DATASETS:
        for what in requested:
            print(fetch(dataset, what))


if __name__ == "__main__":
    main(sys.argv[1:])
