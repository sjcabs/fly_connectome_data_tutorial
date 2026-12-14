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

Rules of thumb:

- Every dependency goes in a `pixi.toml` with a committed `pixi.lock`. Run
  `pixi lock` after changing dependencies. Tell the course infrastructure team
  about anything that is not on conda-forge or PyPI.
- The lead notebook must run without the reference tutorial, the skills, or
  any login.
- `lead/tests` runs every preset against every dataset it claims; CI runs it on
  each pull request.
