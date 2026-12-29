# Data Model: Fake CSV Generator

## Definition

| Attribute | Rules |
|---|---|
| `fields` | Ordered, at least one, names unique and non-empty |

## Field

`Field` is an abstract base holding `name`. Each type is a subclass (`IntegerField`,
`DecimalField`, `TextField`, `CategoryField`, `DateField`, `DatetimeField`, `BooleanField`,
`IdentifierField`) that checks its own settings and produces its own values. `type` is the
name used in definition files.

Settings by type:

| Type | Settings | Rules |
|---|---|---|
| `integer`, `decimal` | `distribution` (required), `min`, `max` (optional), `decimals` (decimal only, default 2) | `min` < `max`; `decimals` 0 to 15 |
| `text` | exactly one of `kind` or `pattern` | `kind`: `name`, `email`, `street_address`, `company` |
| `category` | `values` (required): value to weight | at least one; weights > 0 |
| `date`, `datetime` | `start`, `end` (required) | `start` <= `end`; written as ISO 8601 |
| `boolean` | `true_rate` (default 0.5) | 0 to 1; written `true` / `false` |
| `identifier` | `pattern` (optional) | unique in clean data |

**Distribution**: `uniform(low, high)`, `normal(mean, std)`, `lognormal(median, sigma)`.
Rules: `low` < `high`; `std`, `median` and `sigma` greater than 0. A distribution whose draws
could overflow a floating-point number is rejected, as are category weights whose total does.

**Pattern**: `#` is a digit, `?` an uppercase letter, `\` makes the next character literal.
An identifier pattern needs at least one placeholder, and must be able to hold the last
number used, `id_start + rows - 1`. This is checked at generation, when both are known.

## Arguments

| Argument | Rules |
|---|---|
| `rows` | required, 0 or more |
| `id_start` | default 1, 0 or more |
| `seed` | optional |
| `out` | required; missing parent folders are created; an existing file is replaced |

## Result

`path`, `seed`, `rows`.

## Order of work

Load, validate, generate values, write. Any validation error stops before anything is written.
