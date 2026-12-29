# Interface: Python API and command line

## Python

```python
from spec_contract_pipeline_dev.datagen import generate, load_definition

definition = load_definition("examples/orders.toml")
result = generate(definition, rows=1000, out="data/orders.csv",
                  seed=42, id_start=1)
result.path, result.seed, result.rows
```

- `generate` also accepts a `Definition` built in code from one class per field type, for
  example `CategoryField("status", {"new": 1, "shipped": 3})`.
- `seed=None` picks a seed and returns it.
- `id_start` defaults to 1. Argument rules are in [data-model.md](../data-model.md).
- Invalid input raises `DefinitionError`, naming the field or argument and the problem.
- In code, leaving out a required setting or passing one that the type does not have is an
  ordinary Python `TypeError`.
- Tests call `generate` with pytest's `tmp_path`; no plugin is needed.

## Command line

```text
fakecsv DEFINITION --rows N --out FILE [--seed N] [--id-start N]
```

Exit 0 on success, printing the seed and the path. Exit 2 on a usage or definition
error, including a missing or unreadable definition file, with the message on standard error
and nothing written. Exit 1 if the output cannot be written, leaving no partial file.
`fakecsv` is added under `[project.scripts]`.
