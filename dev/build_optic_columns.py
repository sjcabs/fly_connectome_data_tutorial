"""Build the per-neuron optic lobe column counts used by reference chapter 08.

Every FAFB v783 synapse in the optic lobe (ME, LO, LOP, AME) carries a visual
column, `optic_columnid` (for example "right_93"), and a quality value,
`optic_column_mean_dist_nm`: the mean distance to the five nearest synapses of
the columnar neurons that define the columns. The FAFB synapse table is 2 GB,
so this script reduces it to one small table:

    reference/data/fafb_783_optic_column_counts.parquet
    columns: fafb_783_id, hemisphere, column_id, neuropil, n_pre, n_post

One row per neuron, column and neuropil. n_pre counts the neuron's output
(presynaptic) synapses in that column, n_post its input (postsynaptic) ones.
Synapses further than MAX_DIST_NM from the column cloud are dropped. Only
neurons listed in the FAFB metadata are kept.

The column ids map to eye coordinates (p, q) through the public
compiled_data/fafb_783/fafb_783_cell_dcv_column_summary.csv.

The script streams about 2 GB from the public bucket and takes about 5 minutes.

Usage:  python dev/build_optic_columns.py
"""
from pathlib import Path
import time

import gcsfs
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

BUCKET = "lee-lab_brain-and-nerve-cord-fly-connectome"
SYNAPSES = f"{BUCKET}/compiled_data/fafb_783/fafb_783_synapses.parquet"
META = f"{BUCKET}/compiled_data/fafb_783/fafb_783_meta.feather"
OUTPUT = Path(__file__).resolve().parents[1] / "reference" / "data" / "fafb_783_optic_column_counts.parquet"
MAX_DIST_NM = 5000  # a column is about 5-10 um across
COLUMNS = ["pre", "post", "neuropil", "optic_columnid", "optic_column_mean_dist_nm"]
KEYS = ["id", "optic_columnid", "neuropil"]


def count_row_group(table):
    """Synapse counts per neuron, column and neuropil, for pre and post partners."""
    table = table.filter(pc.is_valid(table["optic_columnid"]))
    syn = table.to_pandas()
    syn = syn[syn["optic_column_mean_dist_nm"] < MAX_DIST_NM]
    parts = []
    for role in ("pre", "post"):
        n = syn.groupby([role, "optic_columnid", "neuropil"]).size()
        n = n.rename(f"n_{role}").reset_index().rename(columns={role: "id"})
        parts.append(n)
    return parts


def main():
    start = time.time()
    gcs = gcsfs.GCSFileSystem(token="anon")
    with gcs.open(META, "rb") as fh:
        meta_ids = set(pd.read_feather(fh, columns=["fafb_783_id"])["fafb_783_id"].astype(str))
    print(f"{len(meta_ids):,} neurons in the metadata")

    pre_parts, post_parts = [], []
    with gcs.open(SYNAPSES, "rb") as fh:
        pf = pq.ParquetFile(fh)
        for i in range(pf.metadata.num_row_groups):
            pre, post = count_row_group(pf.read_row_group(i, columns=COLUMNS))
            pre_parts.append(pre)
            post_parts.append(post)
            if i % 50 == 0:
                print(f"row group {i}/{pf.metadata.num_row_groups}, {time.time() - start:.0f} s")

    pre = pd.concat(pre_parts).groupby(KEYS)["n_pre"].sum()
    post = pd.concat(post_parts).groupby(KEYS)["n_post"].sum()
    out = pd.concat([pre, post], axis=1).fillna(0).astype("int32").reset_index()
    out["id"] = out["id"].astype(str)
    out = out[out["id"].isin(meta_ids)]

    side_col = out["optic_columnid"].str.split("_", expand=True)
    out = pd.DataFrame({
        "fafb_783_id": out["id"],
        "hemisphere": side_col[0].astype("category"),
        "column_id": side_col[1].astype("int32"),
        "neuropil": out["neuropil"].astype("category"),
        "n_pre": out["n_pre"],
        "n_post": out["n_post"],
    }).sort_values(["fafb_783_id", "hemisphere", "column_id", "neuropil"])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUTPUT, index=False, compression="zstd")
    print(f"{len(out):,} rows, {out['fafb_783_id'].nunique():,} neurons -> {OUTPUT} "
          f"({OUTPUT.stat().st_size / 1e6:.1f} MB, {time.time() - start:.0f} s)")


if __name__ == "__main__":
    main()
