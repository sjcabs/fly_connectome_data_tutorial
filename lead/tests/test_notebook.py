"""Run the solutions notebook for every preset in every dataset it claims,
and for one hand-written filter. The data bundle is optional: without it the
notebook reads the public sources, which is slower the first time.

These take about a minute each, so they are marked `slow`:
    pixi run -e test pytest -q tests -m slow
"""

from pathlib import Path

import nbformat
import pytest
from nbclient import NotebookClient

from workshoplib import PRESETS

LEAD = Path(__file__).parent.parent
CASES = [(d, repr(p)) for p, spec in PRESETS.items() for d in spec["datasets"]]
CASES.append(("fafb_783", repr({"cell_type": "LC4|LPLC2"})))


@pytest.mark.slow
@pytest.mark.parametrize("dataset,selection", CASES)
def test_solutions_notebook_runs(dataset, selection):
    notebook = nbformat.read(LEAD / "tutorial_solutions.ipynb", as_version=4)
    replaced = 0
    for cell in notebook.cells:
        if cell.cell_type != "code":
            continue
        lines = cell.source.split("\n")
        for number, line in enumerate(lines):
            if line.startswith("DATASET = "):
                lines[number] = f'DATASET = "{dataset}"'
                replaced += 1
            if line.startswith("SELECTION = "):
                lines[number] = f"SELECTION = {selection}"
                replaced += 1
        cell.source = "\n".join(lines)
    assert replaced == 2, "The notebook must set DATASET and SELECTION exactly once each"
    NotebookClient(
        notebook, timeout=900, kernel_name="python3",
        resources={"metadata": {"path": str(LEAD)}},
    ).execute()
