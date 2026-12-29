# Research: Fake CSV Generator

## Package placement

- **Decision**: subpackage `spec_contract_pipeline_dev.datagen`.
- **Rationale**: one project, one lock file (Principle IV).
- **Alternatives**: a `uv` workspace member. Worth revisiting if something outside this
  project needs the generator, or if Faker must be kept out of a deployed pipeline.

## Realistic text

- **Decision**: Faker, `en_US` locale; `safe_email` so addresses use reserved domains.
- **Rationale**: covers all four required kinds. Measured on Python 3.14 with Faker 40.83.0,
  per 100,000 values: name 1.0 s, email 1.6 s, street address 2.2 s, company 1.0 s.
- **Alternatives**: hand-written word lists (more code, less realistic); drawing from a
  pre-built pool (faster, but repeats values and is not needed to meet SC-002).
- **Risk**: ten address-like fields come near 30 s. An end-to-end timing test covers it.

## Definition format

- **Decision**: TOML, read with `tomllib`, mapped to dataclasses with hand-written checks.
- **Rationale**: no dependency; comments allowed; Principle IV prefers the standard library.
- **Alternatives**: YAML (needs PyYAML); JSON (no comments); Pydantic (dependency).

## Reproducibility

- **Decision**: a separate `random.Random` and Faker instance for each (field, purpose),
  seeded from SHA-256 of seed, field name and purpose.
- **Rationale**: adding a field, or a later pass such as defect injection, does not shift
  other values. Python's
  `hash()` is salted per process and cannot be used.
- **Limit**: output is identical only for the same locked Python and Faker versions.

## Distributions and hard limits

- **Decision**: uniform, normal and log-normal (the skewed one). Values outside a hard
  limit are redrawn.
- **Rationale**: redrawing avoids a pile-up at the limit (FR-017).
- **Feasibility check**: before generating, compute the chance of a draw landing within the
  limits (`statistics.NormalDist`); reject the definition if it is under 1%.

## Identifiers

- **Decision**: numbered in row order from `id_start`. With a pattern, the number fills the
  placeholders right to left.
- **Rationale**: unique by construction and non-overlapping across files (FR-022).
- **Alternatives**: random with collision checks (cannot guarantee separate files).

## CSV output

- **Decision**: `csv` module defaults (comma, `"` doubled for quotes, CRLF), UTF-8 without
  BOM. No NUL characters.
- **Rationale**: the CRLF default makes values containing CR or LF get quoted.
- **Note for the ingestion feature**: a Spark reader will need multi-line mode and `"` as
  the escape character.
- **Atomicity**: write to temporary files, then rename.
