"""Build the per-neuron synapse counts by neuropil used by the reference chapters.

The reference chapters select neurons by where they make synapses (for example
"at least 100 synapses in the front leg neuropil"). The BANC synapse table is
20 GB, too large to read in a class, so this script reduces the public
per-neuropil edgelist to one small table:

    reference/data/banc_888_neuropil_counts.parquet
    columns: banc_888_id, neuropil, side, output_synapses, input_synapses

Only neurons listed in the BANC metadata are kept. The script streams about
5 GB from the public bucket and takes about 8 minutes.

Usage:  python dev/build_neuropil_counts.py
"""
from pathlib import Path
import time

import gcsfs
import pandas as pd
import pyarrow.ipc as ipc

BUCKET = "lee-lab_brain-and-nerve-cord-fly-connectome"
EDGELIST = f"{BUCKET}/neuron_connectivity/v888/banc_888_edgelist_neuropil_v3.feather"
META = f"{BUCKET}/compiled_data/banc_888/banc_888_meta.feather"
OUTPUT = Path(__file__).resolve().parents[1] / "reference" / "data" / "banc_888_neuropil_counts.parquet"
KEYS = ["id", "neuropil", "side"]


def sum_counts(parts):
    """Collapse a list of partial tables into one row per neuron, neuropil and side."""
    return [pd.concat(parts).groupby(KEYS, dropna=False)["count"].sum().reset_index()]


def main():
    gcs = gcsfs.GCSFileSystem(token="anon")
    with gcs.open(META, "rb") as fh:
        meta_ids = set(pd.read_feather(fh, columns=["banc_888_id"])["banc_888_id"].astype(str))
    print(f"{len(meta_ids):,} neurons in the metadata")

    reader = ipc.open_file(gcs.open(EDGELIST, "rb", block_size=64 * 1024 * 1024))
    partial = {"output_synapses": [], "input_synapses": []}
    id_column = {"output_synapses": "pre_root_888", "input_synapses": "post_root_888"}
    started = time.time()
    for i in range(reader.num_record_batches):
        batch = reader.get_batch(i).to_pandas()
        for name, column in id_column.items():
            kept = batch[batch[column].isin(meta_ids)].rename(columns={column: "id"})
            partial[name].append(kept.groupby(KEYS, dropna=False)["count"].sum().reset_index())
        if i % 100 == 99:
            # Collapse regularly so memory stays small.
            partial = {name: sum_counts(parts) for name, parts in partial.items()}
            print(f"{i + 1} of {reader.num_record_batches} batches, {time.time() - started:.0f} s", flush=True)

    tables = [sum_counts(parts)[0].rename(columns={"count": name}) for name, parts in partial.items()]
    counts = tables[0].merge(tables[1], on=KEYS, how="outer")
    for name in id_column:
        counts[name] = counts[name].fillna(0).astype("int32")
    counts = counts.rename(columns={"id": "banc_888_id"}).sort_values(["banc_888_id", "neuropil", "side"]).reset_index(drop=True)

    # Guard against a silently empty or mismatched result.
    assert len(counts) > 0 and counts["banc_888_id"].isin(meta_ids).all()
    assert not counts.duplicated(["banc_888_id", "neuropil", "side"]).any()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    counts.to_parquet(OUTPUT, compression="zstd", index=False)
    print(f"Wrote {OUTPUT} ({len(counts):,} rows, {counts['banc_888_id'].nunique():,} neurons)")


if __name__ == "__main__":
    main()
