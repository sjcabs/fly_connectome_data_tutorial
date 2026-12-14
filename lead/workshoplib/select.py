"""Choose the neurons that the rest of the notebook works on.

A selection is either the name of a preset (see PRESETS) or a filter on the
metadata table. A filter is a dictionary of {column: pattern}; a neuron is kept
when every column matches its pattern in full. A pattern is a regular
expression, so "LC4|LPLC2" means "LC4 or LPLC2" and "PFL.*" means "anything
starting with PFL". A value may also be a list of exact names, such as
["LC4", "LPLC2"]. A list of such dictionaries keeps neurons matching any one.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

import pandas as pd

from .data import check_dataset, load_meta

# Above this many neurons the later tasks (plots, heatmaps) stop being readable
# and stop fitting the session, so the selection is refused.
MAX_NEURONS = 2000
# Above this many neurons, tables and plots are summarised by cell type.
SUMMARISE_ABOVE = 50

PRESETS: dict[str, dict] = {
    "navigation": {
        "question": "How does the fly keep track of where it is heading?",
        "about": "Central complex compass (EPG), angular velocity (PEN) "
        "and steering output (PFL) neurons.",
        "filters": [{"cell_type": "EPG.*|PEN.*|PFL.*"}],
        "datasets": ["banc_888", "fafb_783"],
    },
    "learning": {
        "question": "Where do teaching signals meet memory?",
        "about": "Mushroom body dopaminergic neurons (PAM, PPL1) and the "
        "mushroom body output neurons they modulate.",
        "filters": [
            {
                "cell_class": "mushroom_body_dopaminergic_neuron"
                "|mushroom_body_output_neuron"
            }
        ],
        "datasets": ["banc_888", "fafb_783"],
    },
    "vision": {
        "question": "How are visual features such as looming read out?",
        "about": "Five visual projection neuron types (LC4, LC6, LC11, LPLC1, "
        "LPLC2) that carry feature signals from the lobula to the central brain.",
        "filters": [{"cell_type": "LC4|LC6|LC11|LPLC1|LPLC2"}],
        "datasets": ["banc_888", "fafb_783"],
    },
    "olfaction": {
        "question": "How is an odour passed from the antenna into the brain?",
        "about": "Receptor neurons and projection neurons of three glomeruli "
        "(DA1, DM1, VA1v).",
        "filters": [
            {"cell_type": "ORN_(DA1|DM1|VA1v)"},
            {"cell_type": "(DA1|DM1|VA1v)_.*PN"},
        ],
        "datasets": ["banc_888", "fafb_783"],
    },
    "neuropeptides": {
        "question": "Which neurons release hormones and peptides?",
        "about": "Neurosecretory cells, which are rich in dense core vesicles.",
        "filters": [{"cell_class": ".*neurosecretory_cell"}],
        "datasets": ["banc_888", "fafb_783"],
    },
    "flight": {
        "question": "How does the haltere steer the wings and head?",
        "about": "Haltere campaniform afferents with wing, neck and haltere "
        "motor neurons. Needs the nerve cord, so BANC only.",
        "filters": [
            {"cell_sub_class": "haltere_campaniform_sensillum_neuron"},
            {"cell_class": "wing_motor_neuron|neck_motor_neuron|haltere_motor_neuron"},
        ],
        "datasets": ["banc_888"],
    },
    "walking": {
        "question": "How do commands from the brain reach the legs?",
        "about": "Walking-related descending neurons (MDN, DNa01, DNa02, DNg100, "
        "DNp09, DNg13) and leg motor neurons. Needs the nerve cord, so BANC only.",
        "filters": [
            {"cell_type": "MDN|DNa01|DNa02|DNg100|DNp09|DNg13"},
            {"cell_class": "leg_motor_neuron"},
        ],
        "datasets": ["banc_888"],
    },
}


@dataclass
class Selection:
    """The chosen neurons, carried through every task in the notebook."""

    dataset: str
    name: str
    filters: list[dict]
    meta: pd.DataFrame = field(repr=False)

    @property
    def ids(self) -> list[str]:
        """Neuron identifiers, as strings."""
        return self.meta["id"].tolist()

    @property
    def summarise_by_type(self) -> bool:
        """True when the group is too big to show neuron by neuron."""
        return len(self.meta) > SUMMARISE_ABOVE

    def __len__(self) -> int:
        return len(self.meta)

    def summary(self) -> pd.DataFrame:
        """Neurons per cell type, with side counts and the commonest transmitter."""
        grouped = self.meta.groupby("cell_type", dropna=False)
        table = pd.DataFrame(
            {
                "neurons": grouped.size(),
                "left": grouped["side"].apply(lambda side: (side == "left").sum()),
                "right": grouped["side"].apply(lambda side: (side == "right").sum()),
                "transmitter": grouped["neurotransmitter_predicted"].agg(
                    lambda values: values.mode().iat[0] if values.notna().any() else None
                ),
            }
        )
        return table.sort_values("neurons", ascending=False)


def list_presets() -> pd.DataFrame:
    """A table of the preset selections and the question each one is for."""
    rows = [
        {
            "preset": name,
            "question": preset["question"],
            "neurons": preset["about"],
            "datasets": ", ".join(preset["datasets"]),
        }
        for name, preset in PRESETS.items()
    ]
    return pd.DataFrame(rows).set_index("preset")


def apply_filters(meta: pd.DataFrame, filters: list[dict]) -> pd.Series:
    """Boolean mask of the rows matching any filter (all columns within one)."""
    keep = pd.Series(False, index=meta.index)
    for one_filter in filters:
        if not one_filter:
            raise ValueError("A filter needs at least one column, e.g. {'cell_type': 'LC4'}.")
        matches_all = pd.Series(True, index=meta.index)
        for column, pattern in one_filter.items():
            if column not in meta.columns:
                close = difflib.get_close_matches(column, meta.columns, n=3)
                hint = f" Did you mean {', '.join(close)}?" if close else ""
                raise ValueError(f"The metadata has no column {column!r}.{hint}")
            values = meta[column].astype("string")
            if isinstance(pattern, str):
                # A name that exists exactly as written is taken literally, so
                # that names such as "VP1m+VP5_ilPN", whose characters mean
                # something in a pattern, still work. Anything else is a pattern.
                matches = (values == pattern).fillna(False).astype(bool)
                if not matches.any():
                    matches = values.str.fullmatch(pattern).fillna(False).astype(bool)
            else:
                # A list holds exact values, not patterns.
                exact = "|".join(re.escape(str(value)) for value in pattern)
                matches = values.str.fullmatch(exact).fillna(False).astype(bool)
            matches_all &= matches
        keep |= matches_all
    return keep


def suggest_values(meta: pd.DataFrame, filters: list[dict]) -> str:
    """For an empty selection, list similar values that do exist."""
    lines = []
    for one_filter in filters:
        for column, pattern in one_filter.items():
            if not isinstance(pattern, str):
                continue
            values = meta[column].dropna().astype(str).unique().tolist()
            close = []
            for part in pattern.replace(".*", "").split("|"):
                close += difflib.get_close_matches(part, values, n=3, cutoff=0.6)
                close += [value for value in values if value.startswith(part)][:3]
            if close:
                lines.append(f"  {column}: {', '.join(sorted(set(close))[:8])}")
    return "\n".join(lines)


def select_neurons(
    dataset: str,
    selection: str | dict | list[dict] = "navigation",
    meta: pd.DataFrame | None = None,
    verbose: bool = True,
) -> Selection:
    """Pick neurons by preset name or by metadata filter, and check the result.

    Raises ValueError, with advice, when the selection is empty, too large, or
    a preset that this dataset cannot answer.
    """
    check_dataset(dataset)
    if isinstance(selection, str):
        if selection not in PRESETS:
            raise ValueError(
                f"Unknown preset {selection!r}. Presets: {', '.join(PRESETS)}. "
                "Or pass a filter such as {'cell_type': 'LC4|LPLC2'}."
            )
        preset = PRESETS[selection]
        if dataset not in preset["datasets"]:
            raise ValueError(
                f"The {selection!r} preset needs {' or '.join(preset['datasets'])}; "
                f"{dataset} does not contain those neurons."
            )
        name, filters = selection, preset["filters"]
    else:
        name = "custom"
        filters = [selection] if isinstance(selection, dict) else list(selection)

    if meta is None:
        meta = load_meta(dataset)
    chosen = meta[apply_filters(meta, filters)].reset_index(drop=True)

    if chosen.empty:
        suggestions = suggest_values(meta, filters)
        raise ValueError(
            f"No neurons in {dataset} match {filters}."
            + (f"\nSimilar values that exist:\n{suggestions}" if suggestions else "")
        )
    if len(chosen) > MAX_NEURONS:
        biggest = chosen["cell_type"].value_counts().head(5)
        raise ValueError(
            f"{len(chosen):,} neurons match, and the limit is {MAX_NEURONS:,}. "
            "Narrow the filter, for example to a few cell types. "
            f"Largest types here: {', '.join(f'{k} ({v})' for k, v in biggest.items())}."
        )

    result = Selection(dataset=dataset, name=name, filters=filters, meta=chosen)
    if verbose:
        untyped = chosen["cell_type"].isna().sum()
        print(
            f"{name}: {len(chosen):,} neurons of "
            f"{chosen['cell_type'].nunique()} cell types in {dataset}"
            + (f" ({untyped} without a cell type)" if untyped else "")
        )
        if result.summarise_by_type:
            print("Large group: later tasks summarise it by cell type.")
    return result
