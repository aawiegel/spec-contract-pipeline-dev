# Tasks: Fake CSV Generator

**Input**: Design documents in `specs/001-fake-csv-generator/`: [plan.md](./plan.md),
[spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md),
[contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Required by the constitution (Principle II). In each phase, write the tests first,
run them and see them fail, then implement.

## Format: `- [ ] ID [P?] [Story?] Description`

- **[P]**: different file from the tasks around it and no dependency on an unfinished one
- **[US#]**: user story from spec.md

## Phase 1: Setup

- [ ] T001 Add `faker` as a dependency and `pytest` and `ruff` as development dependencies with `uv add`, updating `pyproject.toml` and `uv.lock`
- [ ] T002 Configure pytest (`testpaths`) and ruff (target Python 3.12, with the `ANN` rules that require type hints) in `pyproject.toml`
- [ ] T003 [P] Create the package and test folders with `src/spec_contract_pipeline_dev/datagen/__init__.py` and `tests/datagen/__init__.py`

## Phase 2: Foundational (blocks all stories)

**Purpose**: the definition model and seeded random streams that every story uses.

### Tests

- [ ] T004 [P] Test in `tests/datagen/test_definition.py`: a valid `Definition` is accepted; empty, unnamed or duplicate fields and unknown types raise `DefinitionError` naming the field and problem
- [ ] T005 [P] Test in `tests/datagen/test_values.py`: the stream for (seed, field, purpose) repeats across processes, and differs when any of the three differs

### Implementation

- [ ] T006 [P] Implement `DefinitionError` and the `Definition` and `Field` dataclasses in `src/spec_contract_pipeline_dev/datagen/definition.py`, validating data-model.md `Definition.fields`, `Field.name` and `Field.type`
- [ ] T007 [P] Implement derived streams (SHA-256 seeded `random.Random`, per research.md) in `src/spec_contract_pipeline_dev/datagen/values.py`

**Checkpoint**: `uv run pytest` passes.

## Phase 3: User Story 1 - Generate a clean file (P1) 🎯 MVP

**Goal**: a definition and row count produce a clean CSV, from Python or the command line.

**Independent Test**: generate from a definition with every field type; check header, row
count, value forms, distributions and limits.

### Tests

- [ ] T008 [P] [US1] Test in `tests/datagen/test_definition.py`: TOML loading per contracts/definition-format.md, unknown keys rejected, `examples/orders.toml` loads, and rejection of each bad type setting, distribution, limit and pattern in data-model.md "Field"
- [ ] T009 [P] [US1] Test in `tests/datagen/test_values.py`: each type's form and distribution over a large sample; hard limits never broken and no pile-up at a limit; each text kind and pattern; identifiers unique, honouring `id_start`, with non-overlapping ranges sharing none
- [ ] T010 [P] [US1] Test in `tests/datagen/test_generate.py`: header and row order, zero rows gives a header only, quoting and UTF-8, the same seed in two separate processes gives byte-identical files, invalid `rows`, `id_start` or pattern capacity is rejected, a missing output folder is created, nothing written on invalid input
- [ ] T011 [P] [US1] Test in `tests/datagen/test_cli.py`: arguments and exit codes per contracts/interfaces.md, and output identical to the Python API

### Implementation

- [ ] T012 [US1] Validate type settings in `src/spec_contract_pipeline_dev/datagen/definition.py`: data-model.md `Field.distribution`, `Field.min`, `Field.max`, `Field.decimals`, `Field.kind`, `Field.pattern`, `Field.values`, `Field.start`, `Field.end`, `Field.true_rate`, including the 1% feasibility check from research.md
- [ ] T013 [US1] Add `load_definition` (TOML, unknown keys rejected) to `src/spec_contract_pipeline_dev/datagen/definition.py`
- [ ] T014 [US1] Implement values for numeric, category, date, datetime and boolean fields in `src/spec_contract_pipeline_dev/datagen/values.py`, redrawing values outside limits
- [ ] T015 [US1] Implement Faker text kinds (`en_US`, `safe_email`), patterns and numbered identifiers in `src/spec_contract_pipeline_dev/datagen/values.py`
- [ ] T016 [US1] Implement `generate` and its result object in `src/spec_contract_pipeline_dev/datagen/generate.py`: validate the definition and arguments (including identifier pattern capacity and data-model.md "Arguments"), build rows, write the CSV to a temporary file then rename
- [ ] T017 [US1] Export the public API from `src/spec_contract_pipeline_dev/datagen/__init__.py`
- [ ] T018 [US1] Implement the command line in `src/spec_contract_pipeline_dev/datagen/__main__.py` and add `fakecsv` under `[project.scripts]` in `pyproject.toml`
- [ ] T019 [US1] Write the sample definition in `examples/orders.toml`, matching contracts/definition-format.md

**Checkpoint**: the "Clean data", "Separate files" and "Invalid definition" sections of
quickstart.md pass.

## Phase 4: User Story 2 - Reproducible fixtures (P2)

**Goal**: tests get identical data on every run, and any run can be repeated.

**Independent Test**: generate twice with one seed and compare; repeat an unseeded run from
its reported seed.

### Tests

- [ ] T020 [US2] Test in `tests/datagen/test_generate.py`: `seed=None` picks a seed and returns it, and reusing it reproduces the file byte for byte
- [ ] T021 [US2] Test in `tests/datagen/test_cli.py`: without `--seed` the seed used is printed

### Implementation

- [ ] T022 [US2] Make the seed optional in `src/spec_contract_pipeline_dev/datagen/generate.py`
- [ ] T023 [US2] Make `--seed` optional and print the seed in `src/spec_contract_pipeline_dev/datagen/__main__.py`

**Checkpoint**: User Stories 1 and 2 pass.

## Phase 5: Polish

- [ ] T024 [P] Add a timing test for 100,000 rows of ten fields, including address fields, in under 30 seconds in `tests/datagen/test_performance.py`
- [ ] T025 [P] Document installation, the definition file, the command line and use in tests in `README.md`
- [ ] T026 Run all of quickstart.md, then `uv run pytest`, `uv run ruff check` and `uv run ruff format --check`, fixing what fails
- [ ] T027 [P] Record lessons about the spec-driven workflow in `specs/001-fake-csv-generator/lessons.md`

## Dependencies and order

Setup → Foundational → US1 → US2 → Polish.

## Parallel opportunities

- **Foundational**: T004 and T005 together; then T006 and T007.
- **US1**: T008 to T011 together. Implementation is mostly sequential.
- **Polish**: T024, T025, T027.

## Implementation strategy

Stop for review and a commit at each of these points, with `uv run pytest`,
`uv run ruff check` and `uv run ruff format --check` passing:

1. Setup and Foundational (T001 to T007)
2. US1, clean files (T008 to T019)
3. US2, reproducibility (T020 to T023)
4. Polish (T024 to T027), before the feature is merged
