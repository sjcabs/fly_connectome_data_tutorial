"""Turn the notebook source (dev/tutorial.py) into the two notebooks in lead/.

    cd lead
    pixi run python ../dev/make_notebooks.py            # write both notebooks
    pixi run python ../dev/make_notebooks.py --run      # also execute solutions
    pixi run -e render python ../dev/make_notebooks.py --render   # also write tutorial_completed.ipynb

The source is a Jupytext "percent" script. In a code cell, lines between
`# SOLUTION` and `# END SOLUTION` are kept in tutorial_solutions.ipynb and
replaced by a `...` placeholder in tutorial.ipynb, the student version.

`--render` executes the solutions and keeps the outputs in
tutorial_completed.ipynb, with plotly figures as static PNGs so GitHub can
show them. It needs kaleido and a Chrome or Chromium (set BROWSER_PATH if it
is not found).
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
# GitHub does not resolve relative image paths in rendered notebooks.
IMAGES_URL = "https://raw.githubusercontent.com/sjcabs/fly_connectome_data_tutorial/main/lead/images/"
RENDER_SETUP = (
    "import plotly.io as pio\n"
    "pio.renderers.default = 'png'\n"
    "pio.renderers['png'].width, pio.renderers['png'].height = 1000, 700"
)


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


def execute(notebook: nbformat.NotebookNode) -> None:
    from nbclient import NotebookClient

    NotebookClient(notebook, timeout=900, kernel_name="python3",
                   resources={"metadata": {"path": str(LEAD)}}).execute()


def render() -> nbformat.NotebookNode:
    """Solutions notebook, executed, with static figures and absolute image links."""
    notebook = build(keep_solutions=True)
    notebook.cells.insert(0, nbformat.v4.new_code_cell(RENDER_SETUP))
    execute(notebook)
    notebook.cells.pop(0)
    for cell in notebook.cells:
        if cell.cell_type == "markdown":
            cell.source = cell.source.replace("](images/", f"]({IMAGES_URL}")
        else:
            for output in cell.get("outputs", []):
                # Keep only the static image where plotly left other formats too.
                data = output.get("data", {})
                if "image/png" in data:
                    for key in [k for k in data if k not in ("image/png", "text/plain")]:
                        del data[key]
    notebook.cells.insert(0, nbformat.v4.new_markdown_cell(
        "> The completed notebook: run end to end with the workshop data bundle, "
        "outputs kept so it reads on GitHub. To work through it yourself, open "
        "`tutorial.ipynb`."
    ))
    return notebook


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
    parser.add_argument("--render", action="store_true",
                        help="also write tutorial_completed.ipynb with outputs")
    arguments = parser.parse_args()

    nbformat.write(build(keep_solutions=False), LEAD / "tutorial.ipynb")
    solutions = build(keep_solutions=True)
    if arguments.run:
        execute(solutions)
        # Outputs are checked by running, but not saved: the plots are large.
        for cell in solutions.cells:
            if cell.cell_type == "code":
                cell.outputs, cell.execution_count = [], None
    nbformat.write(solutions, LEAD / "tutorial_solutions.ipynb")
    print("Wrote", LEAD / "tutorial.ipynb", "and", LEAD / "tutorial_solutions.ipynb")
    if arguments.render:
        nbformat.write(render(), LEAD / "tutorial_completed.ipynb")
        print("Wrote", LEAD / "tutorial_completed.ipynb")
