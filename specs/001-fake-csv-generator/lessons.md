# Lessons: spec-driven workflow, feature 001

## Scope

- The first description grew through specify and clarify: hard limits, an out-of-limits
  defect, a command line and identifier ranges were all added along the way.
- The defects were split into their own spec only after tasks existed, which meant editing
  every document. Deciding the first deliverable before planning would have been cheaper.
- Under flow-forward, the split also had to happen before merge, so that 001 would not be
  frozen with unbuilt stories in it.

## Checks that paid off

- `/speckit-analyze` found that no test for repeatable output preceded the code, and that
  one foundation test depended on a later task.

## Test-first

- "Seen to fail" was too loose: a missing module counted. The constitution now requires the
  failure to come from the behaviour under test (1.1.1).
- Running tests against stubs exposed tests that accepted empty strings or empty lists.
- A test can still be weak after passing that step: two `all(...)` checks over an empty
  list were only caught in a later refactor.
- Two crashes on bad input came from probing beyond what any requirement listed.

## Design

- The plan said "no class hierarchy" and was implemented with a `match` on the field type.
  The problem only showed when reading the code, and was refactored to one class per type.
  Checking that the output stayed byte-identical made this safe.
- Completed tasks still name `values.py`, which the refactor replaced with `fields.py` and
  `streams.py`. The plan describes the current layout.

## Tooling

- `ruff` also checked Spec Kit's scripts and reformatted code blocks in specs, so both
  folders are excluded.
