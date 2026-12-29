# Data Model: Fake CSV Generator

## Definition

| Attribute | Rules |
|---|---|
| `fields` | Ordered, at least one, names unique and non-empty |

## Field

`name`, `type`, plus settings for its type:

| Type | Settings | Rules |
|---|---|---|
| `integer`, `decimal` | `distribution`, `min`, `max`, `decimals` (decimal only, default 2) | `min` < `max` |
| `text` | exactly one of `kind` or `pattern` | `kind`: `name`, `email`, `street_address`, `company` |
| `category` | `values`: value to weight | at least one; weights > 0 |
| `date`, `datetime` | `start`, `end` | `start` <= `end`; written as ISO 8601 |
| `boolean` | `true_rate` (default 0.5) | written `true` / `false` |
| `identifier` | `pattern` (optional) | unique in clean data |

**Distribution**: `uniform(low, high)`, `normal(mean, std)`, `lognormal(median, sigma)`.

**Pattern**: `#` is a digit, `?` an uppercase letter, `\` makes the next character literal.
An identifier pattern needs at least one placeholder and capacity for `id_start + rows`.

## Result

`path`, `seed`, `rows`.

## Order of work

Load, validate, generate values, write. Any validation error stops before anything is written.
