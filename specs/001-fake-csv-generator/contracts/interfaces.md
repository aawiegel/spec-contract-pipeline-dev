# Interface: Python API and command line

## Python

```python
from spec_contract_pipeline_dev.datagen import generate, load_definition

definition = load_definition("examples/orders.toml")
result = generate(definition, rows=1000, out="data/orders.csv",
                  seed=42, id_start=1)
result.path, result.seed, result.rows
```

- `generate` also accepts a `Definition` built in code (`Field`).
- `seed=None` picks a seed and returns it.
- Invalid input raises `DefinitionError`, naming the field and problem.
- Tests call `generate` with pytest's `tmp_path`; no plugin is needed.

## Command line

```text
fakecsv DEFINITION --rows N --out FILE [--seed N] [--id-start N]
```

Exit 0 on success, printing the seed and the path. Exit 2 on a usage or definition
error, with the message on standard error and nothing written. `fakecsv` is added under `[project.scripts]`.
