---
name: coding-standards
description: Python and SQL coding standards (naming, type hints, docstrings, ruff/sqlfluff, table/column conventions). Use before writing or modifying any Python or SQL.
---

# Python and SQL Standards

## How to Use These Guidelines

**Do** and **Do not** are mandatory. Flag violations in PRs and cite the rule.

**Consider** and **Consider not** are good practice, not hard rules.

---

## General Standards

These apply to both Python and SQL.

### Naming

**Do** use descriptive, semantic names that make code self-documenting. A name should not need a comment to explain it.

**Do** separate words with underscores: `order_total`, not `ordertotal`.

**Do not** use single-letter names or table aliases. The only exception is loop variables (`i`, `j`).

**Consider not** using abbreviations or contractions: `get_customer`, not `get_cust`. Keep names to an understandable length.

### Comments

**Do** explain the why, not the what. Reserve comments for complex algorithms, non-obvious business logic, workarounds, and known limitations.

**Do not** comment every line. It hinders readability.

**Do not** leave commented-out code in the codebase. Git history exists for this.

**Do not** merge TODO comments into the main branch. They are fine as reminders on your own working branch; track outstanding work in the backlog.

---

## Python Standards

### Formatting

**Do** use Ruff for all formatting and linting, with a line length of 88.

**Do** follow PEP 8 casing: `snake_case` for variables, functions, and methods; `PascalCase` for classes; `ALL_CAPS` for constants.

**Do not** add type or scope prefixes to names (e.g., `str_`, `m_`).

**Do** use blank lines to separate groups of logically related statements, typically 1–5 statements per group.

```python
subtotal = sum(line.price * line.quantity for line in order.lines)
discount = subtotal * discount_rate

tax = (subtotal - discount) * tax_rate
total = subtotal - discount + tax

order.total = total
repository.save(order)
```

### Type Hints

**Do** include type hints for all function parameters and return values.

**Do** use modern hints: `list[str]`, not `List[str]`; `dict[str, int]`, not `Dict[str, int]`.

```python
def load_orders(
    path: str,
    region: str = "north",
    statuses: list[str] | None = None,
    limit: int = 100,
) -> pd.DataFrame:
```

**Consider** creating a named type for complex nested definitions, e.g. `dict[str, list[tuple[str, float]]]`.

**Do not** build long unions such as `str | int | float | dict`. Use a named type, or `object` when any value is accepted. Do not use `Any`.

### Docstrings

**Do** give every function a docstring with a brief description, an `Args` section, and a `Returns` section. Leave out `Args` when there are no parameters, and `Returns` when the function returns `None`.

**Do not** require `Args` or `Returns` sections in the docstrings of tests, test helpers, or fixtures. They need only the brief description.

**Consider** including example usage when the behaviour is non-obvious.

```python
def apply_discount(
    orders: pd.DataFrame, rate: float = 0.1, minimum: float = 50.0
) -> pd.DataFrame:
    """
    Discount orders that meet a minimum total.

    Args:
        orders: DataFrame with an order_total column
        rate: Fraction to take off each qualifying order
        minimum: Smallest order total that qualifies

    Returns:
        Copy of the DataFrame with discounted order totals

    Example:
        >>> orders = pd.DataFrame({"order_total": [20.0, 80.0]})
        >>> apply_discount(orders, rate=0.25)["order_total"].tolist()
        [20.0, 60.0]
    """
```

### Comment Examples

```python
# Bad: restates the code
retry_count += 1  # Increment retry count

# Good: explains a business rule the code cannot show
# The warehouse closes its books at 02:00, so earlier orders belong to yesterday
business_date = (ordered_at - timedelta(hours=2)).date()
```

### Module Organisation

**Do** keep related functionality in one module, named for its purpose.

### Testing

**Do** write pytest tests for all new functions.

**Do** mirror the source structure: `src/shop/pricing.py` maps to `tests/shop/test_pricing.py`.

**Do** cover the happy path and any error conditions.

**Consider** covering demonstrated edge cases.

**Consider not** writing edge case tests only to claim coverage. Overly defensive tests pollute the suite.

**Do** use clear, descriptive test names.

**Do** write assertion messages that state the requirement violated, not the expected value, which the assertion already shows.

```python
def test_apply_discount_skips_small_orders():
    """Test that orders under the minimum keep their total."""
    ...
    # Bad: restates the assertion
    assert total == 20.0, "total should be 20.0"

    # Good: describes the requirement
    assert total == 20.0, "Orders below the minimum must not be discounted."
```

---

## SQL Standards

### Tools

**Consider** using `sqlfluff`, the SQL equivalent of Ruff, to format and lint SQL.

### Table and Column Names

**Do** use lowercase for all table and column names.

**Do** use singular table names: `book`, not `books`; `loan_event`, not `loan_events`.

**Do** use descriptive ID names: `member_id`, not `id`.

**Do** name foreign keys as closely as possible to the column they reference: `loan.book_id` for `book.book_id`, not `loan.item_ref`.

**Do** use suffixes to mark a table's domain where applicable. For example, `loan_rejected` holds rejected rows for `loan`, which keeps related tables grouped.

**Do** add comments on both tables and columns for context that names cannot carry.

**Consider** including units in column names. If that makes the name too long, put the unit in the column comment and/or data contract.

### Table Aliases

**Consider not** aliasing tables. Most names are short enough to use as-is.

**Do** alias schema-qualified paths, and self-joins where two references must be told apart.

**Do** use the `AS` keyword when aliasing, for clarity.

```sql
-- Good: no unnecessary aliases
SELECT
    member.member_id,
    loan.loan_id,
    book.title
FROM member
    JOIN loan
        ON member.member_id = loan.member_id
    JOIN book
        ON loan.book_id = book.book_id

-- Good: necessary aliases for schema-qualified paths
SELECT
    member.member_id,
    loan.loan_id
FROM raw.library.member AS member
    JOIN raw.circulation.loan AS loan
        ON member.member_id = loan.member_id

-- Bad: single-letter aliases
SELECT m.member_id, l.loan_id
FROM member m
    JOIN loan l
        ON m.member_id = l.member_id
```

### Query Formatting

**Do** capitalise SQL keywords: `SELECT`, `FROM`, `WHERE`, `JOIN`.

**Do** put one column per line in multi-column `SELECT` statements.

**Do** indent `JOIN` and `WHERE` clauses to show query structure.

**Do** use CTEs for complex conditions rather than deeply nested subqueries.

```sql
WITH recent_loan AS (
    SELECT
        loan_id,
        member_id,
        loaned_at
    FROM loan
    WHERE loan_status = 'RETURNED'
        AND loaned_at >= '2026-01-01'
)
SELECT
    member.member_id,
    member.home_branch,
    COUNT(recent_loan.loan_id) AS loan_count
FROM member
    LEFT JOIN recent_loan
        ON member.member_id = recent_loan.member_id
GROUP BY member.member_id, member.home_branch
ORDER BY member.member_id;
```

### Comment Examples

**Do** use `--` for all SQL comments.

```sql
-- Loans before 2025-07-01 had a 14-day term rather than 21,
-- so overdue rates are not comparable across that date.
WHERE loan.loaned_at >= '2025-07-01'
```
