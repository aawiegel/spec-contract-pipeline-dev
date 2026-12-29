# Interface: definition file (TOML)

Attribute rules are in [data-model.md](../data-model.md). Unknown keys are errors.

```toml
[[fields]]
name = "order_id"
type = "identifier"
pattern = "ORD-#####"

[[fields]]
name = "email"
type = "text"
kind = "email"

[[fields]]
name = "amount"
type = "decimal"
distribution = { kind = "lognormal", median = 40.0, sigma = 0.8 }
min = 0

[[fields]]
name = "status"
type = "category"
values = { new = 0.2, shipped = 0.7, returned = 0.1 }

[[fields]]
name = "ordered_on"
type = "date"
start = 2026-01-01
end = 2026-12-28
```
