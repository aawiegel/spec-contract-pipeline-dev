# spec-contract-pipeline-dev

A demo of spec-driven, contract-first development of data pipelines. The rules it follows
are in the [constitution](.specify/memory/constitution.md), and each feature is described
under [specs/](specs/).

## Setup

You need [uv](https://docs.astral.sh/uv/). It installs the right Python version and the
dependencies:

```bash
uv sync
uv run pytest                  # unit tests
uv run pytest -m integration   # slow tests, such as the speed test
```

## Fake CSV generator

`datagen` makes clean, reproducible CSV files from a list of fields.

### Command line

```bash
uv run fakecsv examples/orders.toml --rows 1000 --seed 42 --out data/orders.csv
```

| Option | Meaning |
|---|---|
| `--rows` | Number of data rows (required, 0 or more) |
| `--out` | File to write (required). Missing folders are created; an existing file is replaced |
| `--seed` | Repeats a run. Without it one is picked and printed |
| `--id-start` | First identifier number (default 1) |

The exit code is 0 on success, 2 for a bad command or definition, and 1 if the file cannot
be written.

The same definition, rows, seed and identifier start give the same file, as long as the
Python and library versions are the same. To load a second batch without repeating
identifiers, start it after the first:

```bash
uv run fakecsv examples/orders.toml --rows 1000 --id-start 1001 --out data/orders_2.csv
```

### Definition files

A definition is a TOML file with one `[[fields]]` table per column, in column order. See
[examples/orders.toml](examples/orders.toml).

| `type` | Settings |
|---|---|
| `integer` | `distribution`; optional `min`, `max` |
| `decimal` | `distribution`; optional `min`, `max`, `decimals` (0 to 15, default 2) |
| `text` | one of `kind` (`name`, `email`, `street_address`, `company`) or `pattern` |
| `category` | `values`, a table of value to weight |
| `date`, `datetime` | `start`, `end` (both included) |
| `boolean` | optional `true_rate` (default 0.5) |
| `identifier` | optional `pattern`; numbered in row order |

A `distribution` is one of:

```toml
distribution = { kind = "uniform", low = 1, high = 6 }
distribution = { kind = "normal", mean = 100, std = 15 }
distribution = { kind = "lognormal", median = 40, sigma = 0.8 }  # skewed to the right
```

`min` and `max` are hard limits: values outside them are drawn again, so none pile up on
the limit.

In a `pattern`, `#` is a digit, `?` is an uppercase letter and `\` makes the next character
literal. `ORD-#####` gives `ORD-00001`, `ORD-00002` and so on for an identifier, and random
digits for text.

### In tests

```python
from pathlib import Path

from spec_contract_pipeline_dev.datagen import (
    CategoryField,
    Definition,
    IdentifierField,
    generate,
)


def test_orders(tmp_path: Path) -> None:
    definition = Definition(
        [
            IdentifierField("order_id", pattern="ORD-###"),
            CategoryField("status", {"new": 1, "shipped": 3}),
        ]
    )

    result = generate(definition, rows=10, out=tmp_path / "orders.csv", seed=42)

    assert len(result.path.read_text().splitlines()) == 11
```

`load_definition("examples/orders.toml")` reads a definition file instead. The other field
classes are `IntegerField`, `DecimalField`, `TextField`, `DateField`, `DatetimeField` and
`BooleanField`; distributions are `Uniform`, `Normal` and `Lognormal`.
