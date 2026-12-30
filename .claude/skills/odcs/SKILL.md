---
name: odcs
description: >
  Guide for authoring, editing, and validating Open Data Contract Standard (ODCS) v3.x contracts
  in YAML, including Databricks DQX quality rules. Use whenever the user is creating or editing a
  data contract, adding quality rules or DQX checks, or asking how to structure part of an ODCS
  file, including short requests like "add a quality rule" or "create a contract for this table".
---

# ODCS v3.x Contract Authoring

DQX behaviour described here was checked against the `databricks-labs-dqx` 0.16.0 source. Recheck it
if the project uses another version.

## Example Contract

```yaml
apiVersion: v3.1.0
kind: DataContract
id: library_loan
domain: library
version: 1.0.0
status: active                 # proposed | draft | active | deprecated | retired

description:
  purpose: Loans of library books. One row per loan.
  usage: Join to member on member_id.
  limitations: Does not include in-branch reading.

servers:
  - server: databricks
    type: databricks
    catalog: my_catalog
    schema: circulation

schema:
  - name: loan
    physicalName: loan
    physicalType: table        # table | view
    description: One row per loan. returned_at is NULL while the book is out.
    quality:                   # table-level rules
      - type: custom
        engine: dqx
        description: A book cannot be returned before it was loaned.
        dimension: consistency
        implementation:
          name: returned_after_loaned
          criticality: error
          check:
            function: sql_expression
            arguments:
              expression: returned_at IS NULL OR returned_at >= loaned_at

    properties:
      - name: loan_id
        logicalType: string    # string | integer | number | boolean | date | timestamp | time | object | array
        physicalType: string
        required: true         # NOT NULL
        unique: true
        primaryKey: true
        description: Loan identifier.

      - name: member_id
        logicalType: string
        physicalType: string
        required: true
        description: Borrowing member.
        quality:
          - type: custom
            engine: dqx
            description: member_id must exist in member.
            dimension: consistency
            implementation:
              name: member_exists
              criticality: error
              check:
                function: foreign_key
                arguments:
                  columns: [member_id]
                  ref_table: my_catalog.circulation.member
                  ref_columns: [member_id]

      - name: loan_status
        logicalType: string
        physicalType: string
        required: true
        description: Current state of the loan.
        examples: [OPEN, RETURNED, LOST]
        quality:
          - type: custom
            engine: dqx
            description: Flag unknown statuses without quarantining them.
            dimension: validity
            implementation:
              name: loan_status_in_list
              criticality: warn
              check:
                function: is_in_list
                arguments:
                  column: loan_status
                  allowed: [OPEN, RETURNED, LOST]

      - name: loaned_at
        logicalType: timestamp
        physicalType: timestamp
        required: true
        description: UTC time the book left the library.

      - name: returned_at
        logicalType: timestamp
        physicalType: timestamp
        description: UTC time the book came back. NULL while out.
```

Other optional top-level sections are `team`, `tags`, `slaProperties`, and `support`.

## Columns

Scalar type mapping:

| Source type | `logicalType` | `physicalType` |
|---|---|---|
| `STRING` | `string` | `string` |
| `INT` | `integer` | `int` |
| `BIGINT` | `integer` | `bigint` |
| `FLOAT` / `DOUBLE` | `number` | `double` |
| `DECIMAL(p,s)` | `number` | `decimal(p,s)` |
| `BOOLEAN` | `boolean` | `boolean` |
| `DATE` | `date` | `date` |
| `TIMESTAMP` | `timestamp` | `timestamp` |

**Nested data.** An `object` property nests its own `properties`; an `array` property describes its
elements with `items`. To leave a payload's shape unspecified, set `physicalType: variant` and omit
both.

**Lineage.** For a column carried or derived from another table, set `transformSourceObjects` (source
tables) and `transformLogic` (the expression). Add `transformDescription` only when those and the
`description` do not explain the transformation.

## Descriptions

- State what something means: grain, units, NULL semantics, cross-column rules. Keep it terse, since
  descriptions also serve as Genie instructions.
- Do not include observed counts, ranges, or rates. Those belong in a data profile.
- List allowed values in `examples`, not in prose. Give the complete set for an enum, and about three
  values otherwise.
- Say each thing once. Column caveats go on the column; `purpose`, `usage`, and `limitations` are for
  table-wide concerns.
- If an authoritative field reference exists, use its wording and flag any mismatch with the data.

## Quality Rules

### What DQX runs

DQX (`pip install "databricks-labs-dqx[datacontract]"`) generates checks from these parts of a contract:

| In the contract | Check generated |
|---|---|
| `required: true` | not null |
| `unique: true` (`primaryKey` alone does nothing) | uniqueness |
| `logicalTypeOptions` | pattern, range, length, and format checks |
| The schema itself (every column needs a Unity Catalog `physicalType`) | `has_valid_schema`, strict by default |
| `type: custom`, `engine: dqx`, `implementation.check` | the named DQX function |
| `type: text` | LLM-written checks (needs the `llm` extra) |

**Do not** expect ODCS `metric` / `mustBe` rules or `customProperties` SQL to run. The generator
ignores them without an error.

Do not set `required` or `unique` and also write an explicit rule for the same thing, or the check
runs twice.

### Criticality

`implementation.criticality` is `error` (the row is quarantined) or `warn` (the row is flagged and
kept). It defaults to `error`, including for generated checks. The ODCS `severity` field does not set
it.

### Common functions

| Function | Arguments |
|---|---|
| `is_not_null`, `is_not_null_and_not_empty` | `column` |
| `is_in_list` | `column`, `allowed` |
| `is_not_in_list` | `column`, `forbidden` |
| `is_in_range` | `column`, `min_limit`, `max_limit` |
| `is_not_less_than`, `is_not_greater_than` | `column`, `limit` |
| `is_not_in_future` | `column` |
| `regex_match` | `column`, `regex` |
| `sql_expression` | `expression` (true for a good row) |
| `is_unique` | `columns` |
| `foreign_key` | `columns`, `ref_columns`, `ref_table` |
| `is_aggr_not_less_than` | `column`, `limit`, `aggr_type` |
| `sql_query` | `query` |

### Running the checks

```python
rules = DataContractRulesGenerator(workspace_client=ws).generate_rules_from_contract(
    contract_file=path, process_text_rules=False
)
valid, quarantine = DQEngine(ws).apply_checks_by_metadata_and_split(df, rules)
```

`valid` holds rows with no errors. `quarantine` holds rows with errors or warnings, so `warn` rows
appear in both.

## Before Reporting Done

- Bump the contract `version` when the contract changes.
- Validate every contract with `OpenDataContractStandard.model_validate` (from
  `open_data_contract_standard.model`), using a pytest test that covers all contract files.
- Test each rule with conforming and violating data.
