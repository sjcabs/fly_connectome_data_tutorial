"""Other animals: the same table layout, a different nervous system.

The C. elegans hermaphrodite connectome (Cook et al. 2019, Nature) ships with
the OpenWorm `cect` package. The Platynereis larva (Verasztó et al. 2025,
eLife) ships with workshoplib as two small CSVs. Neither needs a download. We
put each into the same metadata and edgelist layout as the fly data, so the
code from the earlier tasks works on it unchanged.
"""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

import numpy as np
import pandas as pd


def load_celegans() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The adult hermaphrodite worm: (meta, edges) for chemical synapses.

    meta has one row per cell: id (the cell's name), cell_type (the name
    without its left/right/number suffix is not used here; each named cell is
    its own type in the worm), and super_class (sensory, interneuron, motor,
    muscle or other).
    edges has pre, post, count, norm and post_total, as for the fly.
    """
    from cect import Cells
    from cect.Cook2019HermReader import get_instance

    # cect prints progress messages while reading its spreadsheet; hide them.
    with contextlib.redirect_stdout(io.StringIO()):
        connectome = get_instance()
    names = np.array(connectome.nodes)
    # cect stores chemical synapses as matrix[pre, post] = number of synapses.
    matrix = np.asarray(connectome.connections["Generic_CS"])
    pre_index, post_index = np.nonzero(matrix)
    edges = pd.DataFrame(
        {
            "pre": names[pre_index],
            "post": names[post_index],
            "count": matrix[pre_index, post_index].astype(int),
        }
    )
    post_total = edges.groupby("post")["count"].sum()
    edges["post_total"] = edges["post"].map(post_total).astype(int)
    edges["norm"] = edges["count"] / edges["post_total"]

    def kind(name: str) -> str:
        if name in Cells.SENSORY_NEURONS_COOK:
            return "sensory"
        if name in Cells.INTERNEURONS_COOK:
            return "interneuron"
        if name in Cells.MOTORNEURONS_COOK:
            return "motor"
        if name in Cells.PREFERRED_MUSCLE_NAMES:
            return "muscle"
        return "other"

    meta = pd.DataFrame({"id": names})
    meta["cell_type"] = meta["id"]
    meta["super_class"] = meta["id"].map(kind)
    return meta, edges


DATA = Path(__file__).parent / "data"


def load_platynereis() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The three-day-old Platynereis dumerilii larva: (meta, edges).

    Whole body, from Verasztó et al. (2025, eLife): 2,675 skeletons and
    26,881 synapses, exported from the authors' compendium by
    dev/build_platynereis_tables.py. Small enough to ship with workshoplib.

    meta has one row per skeleton: id (its CATMAID skeleton id), name,
    cell_type (blank where the cell is not typed), cell_class (e.g. muscle,
    gland cell), super_class (sensory, interneuron, motor, effector, other,
    or fragment for skeletons without a cell body), segment (episphere,
    segment_0 to segment_3, pygidium), side and transmitter.
    edges has pre, post, count, norm and post_total, as for the fly.
    """
    meta = pd.read_csv(DATA / "platynereis_meta.csv")
    edges = pd.read_csv(DATA / "platynereis_edges.csv")
    post_total = edges.groupby("post")["count"].sum()
    edges["post_total"] = edges["post"].map(post_total).astype(int)
    edges["norm"] = edges["count"] / edges["post_total"]
    return meta, edges
