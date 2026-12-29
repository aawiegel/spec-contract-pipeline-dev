# Interface: defect report (JSON)

Written for every generation, including clean ones. Default path: the CSV path with
`.csv` replaced by `.defects.json`. It has no timestamps, so repeat runs match.

```json
{
  "file": "orders.csv",
  "seed": 42,
  "rows": 1000,
  "id_start": 1,
  "warnings": [],
  "defects": [
    {"kind": "out_of_limits", "field": "amount", "row": 17,
     "original": "35.10", "injected": "-12.40"},
    {"kind": "renamed_column", "field": "status", "row": null,
     "original": "status", "injected": "order_status"}
  ]
}
```

`kind` is one of `missing`, `typo`, `unusual`, `outlier`, `out_of_limits`, `duplicate`,
`missing_column`, `extra_column`, `renamed_column`. Values are the strings as written to
CSV; `original` or `injected` is null where there is none. Defects are ordered by column
defects first, then field order and row.
