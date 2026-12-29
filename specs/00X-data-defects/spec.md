# Feature Specification: Data Defects for the Fake CSV Generator

**Feature Branch**: not yet assigned

**Created**: 2026-12-29

**Status**: Draft, not yet scheduled (number `00X` until it is)

**Extends**: [001 Fake CSV Generator](../001-fake-csv-generator/spec.md)

**Input**: Split out of 001 before implementation. From the original description: "any presence
of outliers for numerical data. We should also be able to induce typos or weird characters at a
certain rate within the files for non-numerical fields."

## What changes from 001

001 generates clean files only. This feature adds opt-in defects to definitions, a defect
report returned to the caller and saved to a file, a way to choose where it is saved, and
warnings. Clean output for a given definition and seed does not change. One 001 rule is
relaxed: the out-of-limits defect may break a field's hard limits.

Requirement numbers are those assigned while this was part of 001.

## Clarifications

### Session 2026-12-29

- Q: How should the list of injected defects be delivered? → A: Returned to the calling code
  and saved as a separate file, by default next to the CSV, in a location that can be changed.
- Q: What should count as an "unusual character" in a text value? → A: Valid but troublesome
  characters only; no invalid bytes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Numeric outliers (Priority: P1)

A developer asks for a share of a numeric field's values to be outliers, to exercise the
pipeline's quality rules.

**Why this priority**: Needed to test rejection of implausible values.

**Independent Test**: Request outliers in one field and check their count and size.

**Acceptance Scenarios**:

1. **Given** a numeric field with an outlier rate and outlier range, **When** a file is
   generated, **Then** that share of values falls in the outlier range.
2. **Given** a non-negative field with an out-of-limits rate, **When** a file is generated,
   **Then** that share of its values is negative and each one is in the defect report.
3. **Given** a field with no outlier setting, **When** a file is generated, **Then** it
   contains no injected outliers.
4. **Given** a file generated with defects, **When** generation finishes, **Then** the caller
   receives the defect report and the same report is saved apart from the CSV.

---

### User Story 2 - Typos and unusual characters (Priority: P2)

A developer asks for typos or unusual characters in non-numeric fields at a chosen rate.

**Why this priority**: Needed to test how the pipeline handles dirty text.

**Independent Test**: Request corruption in one field and check which values changed.

**Acceptance Scenarios**:

1. **Given** a text field with a typo rate, **When** a file is generated, **Then** that share
   of its values contains a typo and all other values are untouched.
2. **Given** a text field with an unusual-character rate, **When** a file is generated,
   **Then** that share of its values contains unusual characters and the file can still be
   read as CSV.
3. **Given** a numeric field, **When** text corruption is requested for it, **Then** the
   definition is rejected.

---

### User Story 3 - Missing values, duplicates and wrong columns (Priority: P3)

A developer makes fixtures that deviate from the clean data in the other ways a pipeline
must catch.

**Why this priority**: Needed to test both quarantining records and stopping a run.

**Independent Test**: Request each fault separately and compare with the clean file.

**Acceptance Scenarios**:

1. **Given** a field with a missing-value rate, **When** a file is generated, **Then** that
   share of its values is empty.
2. **Given** an identifier field with a duplicate rate, **When** a file is generated,
   **Then** that share of rows repeats an identifier from another row.
3. **Given** a request for a missing, extra or renamed column, **When** a file is generated,
   **Then** the header and every row reflect that change and nothing else differs.

### Edge Cases

- A rate of 0 injects nothing; a rate of 1 affects every value; a rate outside 0 to 1 is
  rejected. Duplicates are the exception: at least one original identifier must remain.
- Rates whose rounded counts add up to more than the row count are rejected.
- A rate that does not give a whole number of rows is rounded to the nearest whole number.
- A non-zero rate that rounds to no rows is reported, not silently ignored.
- A value too short to take a typo (for example, one character) is still visibly changed.
- Injected characters include delimiters, quotes and line breaks, which must be escaped so
  that rows and columns stay intact.
- A value receives at most one injected defect. Rates on one field that add up to more
  than 1 are rejected.
- An outlier setting that cannot be met within a field's hard limits is rejected.
- An out-of-limits rate on a field with no hard limit is rejected.
- A structural fault naming a column that does not exist, or adding one that already does,
  is rejected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-006**: Users MUST be able to set, per numeric field, an outlier rate and the range or
  magnitude of the outliers.
- **FR-007**: Users MUST be able to set, per non-numeric field, separate rates for typos and
  for unusual characters.
- **FR-008**: The number of each kind of injected defect MUST equal its rate times the row
  count, rounded to the nearest whole number.
- **FR-009**: The system MUST report every injected defect by row, field, kind and original
  value, so that a test can assert exactly what the pipeline should catch. The report MUST
  be returned to the calling code and saved as a separate file, by default next to the CSV.
  Users MUST be able to choose a different location for it.
- **FR-013**: Users MUST be able to set a missing-value rate for any field and a duplicate
  rate for identifier fields.
- **FR-014**: Users MUST be able to request files with a missing, extra or renamed column.
- **FR-015**: All defects MUST be off unless requested.
- **FR-016**: Users MUST be able to add defects to a definition so that, with the same seed,
  the result differs from the clean file only where defects were injected.
- **FR-018**: Users MUST be able to set, per numeric field with a hard limit, an
  out-of-limits rate. That share of values MUST break a limit and MUST be reported as its
  own defect kind, separate from outliers.
- **FR-021**: Unusual characters MUST be valid text that commonly causes trouble: accented
  and non-Latin letters, emoji, invisible and control characters, and stray quotes,
  delimiters and line breaks. Files MUST remain valid UTF-8.

### Key Entities

- **Defect settings**: the optional rates and column changes added to a definition.
- **Defect record**: one injected defect: kind, field, and where it applies to a value, the
  row, original value and injected value.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-004**: Every injected defect appears in the defect report, and no unreported value
  differs from the clean data for the same seed.
- **SC-005**: Every generated file, including corrupted ones, parses with the expected
  number of rows and columns unless a structural fault was requested.

## Assumptions

- 001 is delivered first.
- Duplicates that repeat an earlier file's identifiers are out of scope.
- Fixtures are made after clean data has been profiled to write the data contracts.
