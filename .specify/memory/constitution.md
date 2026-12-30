<!--
Version change: 1.1.1 → 2.0.0 (major: the serverless compute rule is removed)
Modified principles: none
Modified sections:
- Technology Constraints: code style and pytest rules replaced by one reference to the coding
  standards
- Development Workflow: new rules for an "Out of Scope" section in specs, design choices in
  plans, and recording corrections in a lessons file; the merge checks are run locally
- Spec Persistence: dropped the note that the model is not a production recommendation
Added sections: none
Removed sections: none
Removed rules: serverless compute requirement in Technology Constraints (not needed)
Migration: the unmerged specs/00X-data-defects/spec.md needs an "Out of Scope" section before
planning. Merged feature 001 keeps its frozen artifacts.
Follow-up TODOs: none
-->

# spec-contract-pipeline-dev Constitution

This project builds data pipelines against explicit data contracts, and serves as a sandbox
for trying out spec-driven, contract-first development.

## Core Principles

### I. Contract-First

- Every dataset a pipeline consumes or publishes MUST have a machine-readable contract
  stating at least its columns, types, definitions, nullability, keys and quality rules.
- The contract MUST be committed and reviewed before the code that implements it.
- The contract is the source of truth: where code and contract disagree, the code is wrong
  until the contract is amended.
- Each contract MUST carry a semantic version. A change that can break a consumer, such as
  removing, renaming or retyping a column, or tightening what a producer may send, MUST
  increment the major version and describe the migration.

**Rationale**: Producers and consumers can only rely on what is written down and versioned.

### II. Test-First (NON-NEGOTIABLE)

- A test MUST be written, run and seen to fail before the code that makes it pass.
- That failure MUST come from the behaviour under test. New code is first stubbed with its
  real names and signatures, so that the test calls it and fails on what it does. A missing
  module or name, a syntax error or a broken test setup does not count.
- A test that passes against the stub MUST be pointed out, then strengthened or kept with
  a stated reason.
- Every contract rule MUST have a test with conforming data and a test with violating data.
- A bug fix MUST start with a test that reproduces the bug.

**Rationale**: A test that has never failed has not been shown to check anything.

### III. Fail-Loud Validation

- Data MUST be validated against its contract at every pipeline boundary.
- A record that violates a contract MUST be rejected or quarantined with the rule it broke.
  It MUST NOT be silently dropped, coerced or defaulted.
- A schema-level violation MUST stop the run.
- Each run MUST report how many records were accepted, rejected and quarantined.

**Rationale**: Silent repair hides upstream faults and corrupts downstream data.

### IV. Simplicity (YAGNI)

- Abstractions, dependencies, configuration options and services MUST serve a current,
  specified need.
- Platform and standard-library features MUST be preferred over custom code when they meet
  the requirement.
- Any added complexity MUST be justified in the feature plan, naming the simpler
  alternative and why it was rejected.

**Rationale**: A sandbox teaches most when the workflow is visible, not buried in machinery.

## Technology Constraints

- Python 3.12 or later, managed with `uv`. Dependencies MUST be declared in
  `pyproject.toml` and locked in a committed `uv.lock`.
- Python and SQL code, including tests, MUST follow the
  [coding standards](../../.claude/skills/coding-standards/SKILL.md).
- The target platform is Databricks: Lakeflow Spark Declarative Pipelines, with tables
  governed by Unity Catalog.
- Jobs, pipelines and other workspace resources MUST be defined and deployed with
  Declarative Automation Bundles.
- Credentials and secrets MUST NOT be committed to the repository.
- Contract validation logic SHOULD be testable locally without a Databricks workspace, so
  that the test-first cycle stays fast.

## Development Workflow

- Features MUST follow the Spec Kit sequence: specify, plan, tasks, implement. Clarify and
  analyze are SHOULD steps.
- Each plan MUST include a Constitution Check that addresses all four principles and lists
  the contracts the feature adds or changes.
- Before a change is merged, tests and `ruff` checks MUST pass, and any bundle it changes
  MUST pass `databricks bundle validate`. These checks are run locally; the project does
  not use CI/CD.
- Each spec MUST include an "Out of Scope" section listing what the feature will not do.
  It MUST be agreed before planning starts.
- Each plan MUST state its main design choices, the simplest alternative to each, and
  any preference the project owner has given. Open choices MUST be raised before tasks
  are written.
- When a correction is needed after planning, the feature's `specs/<feature>/lessons.md`
  MUST record what was misunderstood and at which step it could have been caught. The file
  is created if absent and MAY be added to after the feature is merged.

## Spec Persistence

This project uses Spec Kit's
[flow-forward model](https://github.github.io/spec-kit/how-to/persisting-specs.html), so that
the demo shows how its requirements changed over time.

- Feature directories under `specs/` MUST be committed and kept.
- Once a feature is merged, its `spec.md`, `plan.md` and `tasks.md` MUST NOT be edited.
- A change to delivered behaviour MUST start a new feature directory. Its `spec.md` MUST
  name and link each earlier feature it extends or supersedes, and state what changes.
- Data contracts are not feature artifacts. Each is updated in place and versioned as
  Principle I requires, and describes the current agreement.

## Governance

- This constitution takes precedence over other project practices and guidance.
- **Amendments** MUST be made by editing this file, stating the reason in the commit or pull
  request, and describing any migration that existing features need. The project owner
  approves them.
- **Versioning** follows semantic versioning: MAJOR for removing or redefining a principle
  or governance rule, MINOR for adding a principle or section or materially expanding
  guidance, PATCH for clarifications and wording.
- **Compliance** MUST be checked in every feature plan and every review before merge. An
  exception MUST be recorded in the plan with its justification.

**Version**: 2.0.0 | **Ratified**: 2026-12-29 | **Last Amended**: 2026-12-30
