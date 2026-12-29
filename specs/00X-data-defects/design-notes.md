# Design notes carried over from 001

Input for this feature's plan. Nothing here is built by 001.

## Defect injection

- **Decision**: build the clean table, then for each field draw disjoint row sets for its
  defect kinds. Count is `floor(rate * rows + 0.5)`.
- **Rationale**: exact counts, one defect per value. Python's `round` rounds halves to even,
  so it is not used.
- **Rounding overflow**: if rounded counts exceed the row count (0.5 + 0.5 on 3 rows), the
  request is rejected.
- **Duplicates**: copy the identifier of a row with no defect in that field, so at least one
  such row must remain.
- **Typos**: swap, drop, double or replace a character. The result must differ from the
  original and, for categories, must not be another allowed value.
- **Limit**: a typo in a date or true/false value may still be valid (two day digits
  swapped), so a pipeline cannot be expected to catch every reported typo.

## Value defects

| Defect | Allowed on | Settings |
|---|---|---|
| `missing` | any | rate (value becomes empty) |
| `typo`, `unusual` | non-numeric | rate |
| `outliers` | numeric | `rate`, and either `low` + `high` or `factor` |
| `out_of_limits` | numeric with `min` or `max` | rate |
| `duplicate` | identifier | rate |

- Each rate is 0 to 1, and a field's rates add up to at most 1.
- An `outliers` range lies within the hard limits. `factor` places values that many
  standard deviations from the typical value, on a side the limits allow.

## Column defects (`structure`)

`missing` (names), `extra` (new names), `rename` (old to new). Named columns must exist,
new names must not. A column cannot be both missing and renamed, and a missing column cannot
have value defects. Extra columns go last and hold filler words.

## Defect record

`kind`, `field` (name in the definition), `row` (1-based data record, header excluded),
`original`, `injected`. Column defects have no `row`.

## Definition format additions

```toml
# on a field
defects = { typo = 0.02, unusual = 0.01 }
defects = { outliers = { rate = 0.01, low = 1000, high = 5000 }, out_of_limits = 0.01 }
defects = { missing = 0.02 }

# top level
[structure]
extra = ["notes"]
rename = { status = "order_status" }
```

## Interface additions

`generate(..., report=None)`, `--report FILE`, and `defects` and `warnings` on the result.
See [contracts/defect-report.md](./contracts/defect-report.md).
