# Implementation Plan: Fake CSV Generator

**Branch**: `001-fake-csv-generator` | **Date**: 2026-12-29 | **Spec**: [spec.md](./spec.md)

## Summary

A `datagen` subpackage that turns a field definition (a TOML file or Python objects) into a
clean, reproducible CSV file. It is callable from Python and the command line. Defects are a
later feature. Decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12+ (`.python-version` pins 3.12)

**Primary Dependencies**: Faker (built-in realistic text kinds); otherwise the standard
library: `csv`, `json`, `tomllib`, `random`, `hashlib`, `statistics`, `argparse`,
`dataclasses`

**Storage**: Files (TOML definitions in; CSV out)

**Testing**: `pytest`; `ruff` for lint and format (development dependencies)

**Target Platform**: Developer machine and test runners; no Databricks workspace needed

**Project Type**: Library with a command line

**Performance Goals**: 100,000 rows of ten fields in under 30 seconds (SC-002)

**Constraints**: Identical output for identical inputs and locked dependencies; synthetic
data only; nothing written when a definition is invalid

**Scale/Scope**: One file per generation, held in memory

## Constitution Check

Checked against version 1.1.0, before research and again after design.

| Principle | Result | Notes |
|---|---|---|
| I. Contract-First | Pass | No pipeline consumes data yet. Data contracts are written later by profiling this output, before any pipeline code. |
| II. Test-First | Pass | Every requirement gets a failing test before its code. |
| III. Fail-Loud Validation | Pass | Invalid definitions are rejected with the field and reason. Pipeline boundary rules do not apply to a generator. |
| IV. Simplicity | Pass | One runtime dependency, no new project, no plugin system. Field types and distributions are subclasses of one abstract base each, so that all a type needs is in one place. Numeric, range and patterned fields share intermediate base classes. |

**Data contracts added or changed**: none. The files in [contracts/](./contracts/) describe
this package's interfaces, not datasets.

**Technology constraints**: type hints, `uv` with a committed `uv.lock`, `pytest` and `ruff`
apply. Databricks, serverless and bundle rules do not: nothing is deployed.

## Project Structure

### Documentation (this feature)

```text
specs/001-fake-csv-generator/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── definition-format.md
│   └── interfaces.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
src/spec_contract_pipeline_dev/datagen/
├── __init__.py          # public API
├── __main__.py          # command line
├── definition.py        # Definition and TOML loading
├── fields.py            # one class per field type: its checks and values
├── distributions.py     # one class per distribution
├── streams.py           # seeded random streams
├── errors.py            # DefinitionError
└── generate.py          # orchestration and CSV writing

tests/datagen/           # tests by module; distributions are tested through fields
examples/orders.toml     # sample definition used by the quickstart
```

**Structure Decision**: a subpackage of the existing project. A second package would add
build and dependency setup that nothing needs yet.

## Complexity Tracking

No violations.
