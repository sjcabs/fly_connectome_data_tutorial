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

    A download is written to a temporary name and renamed when complete, so an
    interrupted download never leaves a broken file behind.
    """
    entry = check_dataset(dataset)
    if what not in entry["files"]:
        raise ValueError(
            f"{dataset} has no file called {what!r}. "
            f"Choose one of: {', '.join(entry['files'])}."
        )
    file_name = entry["files"][what]
    local_path = data_dir() / dataset / file_name
    if local_path.exists():
        return local_path

    local_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"{BUCKET_URL}/{dataset}/{file_name}"
    partial_path = local_path.parent / (file_name + ".part")
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        total_bytes = int(response.headers.get("content-length", 0))
        with open(partial_path, "wb") as handle, tqdm(
            total=total_bytes, unit="B", unit_scale=True, desc=file_name
        ) as progress:
            for chunk in response.iter_content(chunk_size=1 << 20):
                handle.write(chunk)
                progress.update(len(chunk))
    downloaded_bytes = partial_path.stat().st_size
    if total_bytes and downloaded_bytes != total_bytes:
        partial_path.unlink()
        raise IOError(
            f"Download of {file_name} stopped early "
            f"({downloaded_bytes} of {total_bytes} bytes). Run the cell again."
        )
    partial_path.rename(local_path)
    return local_path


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
