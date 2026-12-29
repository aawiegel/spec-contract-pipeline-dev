# Quickstart: validate the Fake CSV Generator

Run from the repository root after implementation. Interfaces are in
[contracts/](./contracts/).

```bash
uv sync
uv run pytest
uv run pytest -m integration
uv run ruff check && uv run ruff format --check
```

## Clean data

```bash
uv run fakecsv examples/orders.toml --rows 1000 --seed 42 --out /tmp/a.csv
uv run fakecsv examples/orders.toml --rows 1000 --seed 42 --out /tmp/b.csv
cmp /tmp/a.csv /tmp/b.csv
```

Expected: `cmp` prints nothing; no negative amounts.

`examples/orders.toml` is the sample definition.

## Separate files

Generate a second file with `--id-start 1001`. Expected: no `order_id` appears in both.

## Invalid definition

Set `min` above `max` on a numeric field. Expected: exit 2, the message names the field, and no file appears.
