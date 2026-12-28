# For maintainers

How the 2027 materials are organised. Last year's materials are preserved on
the `2026` branch.

```text
lead/        the two-hour notebook, its helper package (workshoplib) and its
             own light environment (pixi.toml, pixi.lock)
reference/   the longer reference tutorial, Python and R (planned; the current
             python/ and R/ folders move here when they are refreshed)
skills/      AI agent skills for connectome analysis (planned)
slides/      the introductory slides (planned)
dev/         notebook sources, the data bundle build script and notes
```

Files here:

- `tutorial.py`: the source of the lead notebook, a Jupytext script. Lines
  between `# SOLUTION` and `# END SOLUTION` are blanked in the student version.
- `make_notebooks.py`: writes `lead/tutorial.ipynb` and
  `lead/tutorial_solutions.ipynb` from that source (`--run` executes it first).
- `build_optic_columns.py`: builds `reference/data/fafb_783_optic_column_counts.parquet`
  (FAFB synapses per neuron per visual column) for reference chapter 08.
- `build_bundle.py`: builds the data bundle (skeletons, synapses and
  predictions for the presets) from the public bucket and Harvard Dataverse.

Rules of thumb:

- Every dependency goes in a `pixi.toml` with a committed `pixi.lock`. Run
  `pixi lock` after changing dependencies. Tell the course infrastructure team
  about anything that is not on conda-forge or PyPI.
- The lead notebook must run without the reference tutorial, the skills, or
  any login.
- `lead/tests` runs every preset against every dataset it claims; CI runs it on
  each pull request.
