"""Turn the notebook source (dev/tutorial.py) into the two notebooks in lead/.

    cd lead
    pixi run python ../dev/make_notebooks.py            # write both notebooks
    pixi run python ../dev/make_notebooks.py --run      # also execute solutions

The source is a Jupytext "percent" script. In a code cell, lines between
`# SOLUTION` and `# END SOLUTION` are kept in tutorial_solutions.ipynb and
replaced by a `...` placeholder in tutorial.ipynb, the student version.
"""

from __future__ import annotations

import argparse
import copy
from pathlib import Path

import jupytext
import nbformat

SOURCE = Path(__file__).parent / "tutorial.py"
LEAD = Path(__file__).parent.parent / "lead"
KERNEL = {"display_name": "Python 3", "language": "python", "name": "python3"}


def strip_solutions(source: str, keep: bool) -> str:
    lines, inside = [], False
    for line in source.split("\n"):
        marker = line.strip()
        if marker == "# SOLUTION":
            inside = True
            if not keep:
                indent = line[: len(line) - len(line.lstrip())]
                lines.append(f"{indent}...  # your code here")
            continue
        if marker == "# END SOLUTION":
            assert inside, "END SOLUTION without SOLUTION"
            inside = False
            continue
        if keep or not inside:
            lines.append(line)
    assert not inside, "SOLUTION without END SOLUTION"
    return "\n".join(lines)


def build(keep_solutions: bool) -> nbformat.NotebookNode:
    notebook = copy.deepcopy(jupytext.read(SOURCE))
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.source = strip_solutions(cell.source, keep_solutions)
    notebook.metadata = {"kernelspec": KERNEL, "language_info": {"name": "python"}}
    return notebook


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--run", action="store_true", help="execute the solutions notebook")
    arguments = parser.parse_args()

    nbformat.write(build(keep_solutions=False), LEAD / "tutorial.ipynb")
    solutions = build(keep_solutions=True)
    if arguments.run:
        from nbclient import NotebookClient

        NotebookClient(solutions, timeout=900, kernel_name="python3",
                       resources={"metadata": {"path": str(LEAD)}}).execute()
        # Outputs are checked by running, but not saved: the plots are large.
        for cell in solutions.cells:
            if cell.cell_type == "code":
                cell.outputs, cell.execution_count = [], None
    nbformat.write(solutions, LEAD / "tutorial_solutions.ipynb")
    print("Wrote", LEAD / "tutorial.ipynb", "and", LEAD / "tutorial_solutions.ipynb")
