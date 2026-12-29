# Feature Specification: Fake CSV Generator

**Feature Branch**: `001-fake-csv-generator`

**Created**: 2026-12-29

**Status**: Implemented

**Input**: User description: "Before we start any pipeline ingestion, let's make a python package that lets us generate fake CSV files to use as ingestion files for this project, but also as test fixtures for our data pipeline. We should be able to specify the fields included in the files, and then the likely distribution of the data and any presence of outliers for numerical data. We should also be able to induce typos or weird characters at a certain rate within the files for non-numerical fields."

**Scope**: clean, reproducible files. Outliers, typos, unusual characters and other defects
from this description are left to a later feature.

## Clarifications

### Session 2026-12-29

- Q: What kind of content should the generated text fields contain? → A: Built-in realistic
  kinds plus custom patterns.
- Q: How should you be able to run the generator outside of a test? → A: From Python code and
  from a command line.
- Q: Should identifiers stay unique across several files of the same kind? → A: Yes; users
  can set where identifiers start.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generate a file from a field definition (Priority: P1)

A pipeline developer describes the fields they want and how their values are distributed,
asks for a number of rows, and gets a CSV file that matches.

**Why this priority**: Without realistic clean files there is nothing to ingest, and no
representative data to profile when writing the first data contracts.

**Independent Test**: Define a few fields, generate a file, and check the header, row count,
value types and value distributions against the definition.

**Acceptance Scenarios**:

1. **Given** a definition with text, numeric, date and category fields, **When** 1,000 rows
   are requested, **Then** the file has one header row with those fields in order and 1,000
   data rows.
2. **Given** a numeric field with a stated distribution and bounds, **When** a file is
   generated, **Then** its values follow that distribution and no value is outside the
   bounds.
3. **Given** an invalid definition, **When** generation is requested, **Then** no file is
   produced and the error names the field and the problem.
4. **Given** a numeric field marked as never negative, with a distribution that reaches
   below zero, **When** a file is generated, **Then** no value is negative and values do not
   pile up at zero.
5. **Given** a text field set to email address and another set to the pattern `ORD-#####`,
   **When** a file is generated, **Then** every clean value has that form.
6. **Given** any valid definition, **When** a file is generated, **Then** it is clean: every
   value is present and valid and identifiers are unique.
7. **Given** two clean files of one definition whose identifier ranges do not overlap,
   **When** both are generated, **Then** no identifier appears in both.
8. **Given** a stored definition, **When** a file is generated from the command line,
   **Then** it matches the file generated from code with the same row count and seed.

---

### User Story 2 - Reproducible fixtures for pipeline tests (Priority: P2)

A developer generates data inside an automated test and gets the same data on every run.

**Why this priority**: Tests that change between runs cannot be trusted.

**Independent Test**: Generate twice with the same definition and seed and compare.

**Acceptance Scenarios**:

1. **Given** the same definition, row count and seed, **When** generated twice, **Then** the
   two files are identical.
2. **Given** a test, **When** it requests a file, **Then** it can do so directly from test
   code without any manual step.

---

### Edge Cases

- Zero rows requested: the file contains only the header.
- Limits that leave a distribution no realistic chance of producing a value are rejected.
- A pattern that cannot produce enough unique identifiers for the requested rows is
  rejected.
- Values containing delimiters or quotes are escaped so that rows and columns stay intact.
- A negative row count or identifier start is rejected.
- A missing output folder is created; an existing output file is replaced.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to define an ordered list of fields, each with a name and a
  type: whole number, decimal, text, category, date, date-time, true/false or identifier.
- **FR-002**: Users MUST be able to set how values are distributed: for numbers at least
  uniform, normal and skewed, with optional hard limits; for categories, the allowed values and
  their relative frequencies; for dates, a range.
- **FR-003**: Users MUST be able to choose the number of rows and where the file is written.
- **FR-004**: The system MUST produce a standard CSV file with a header row, correct quoting
  and UTF-8 encoding.
- **FR-005**: The system MUST produce identical output for the same definition, row count
  and seed, and MUST report the seed it used when none was given.
- **FR-010**: The system MUST reject an invalid definition before writing anything.
- **FR-011**: Definitions MUST be storable in version-controlled files and also usable
  directly from test code.
- **FR-012**: Field definitions MUST use the generator's own format and MUST NOT require a
  data contract.
- **FR-015**: Generated data MUST be clean, and identifiers MUST be unique.
- **FR-017**: Users MUST be able to give a numeric field a hard minimum, maximum or both,
  including "never negative". No generated value may break it. The limit MUST NOT be met by
  moving out-of-range values onto the boundary.
- **FR-019**: Users MUST be able to choose what a text field contains: a built-in realistic
  kind (at least person name, email address, street address and company name) or a custom
  pattern of fixed characters, digits and letters, such as `ORD-#####`. Identifier fields
  MUST also accept a custom pattern.
- **FR-020**: Users MUST be able to generate a file from a command line by giving a stored
  definition, a row count, an output location and optionally a seed. The result MUST be
  identical to generating it from code with the same inputs.
- **FR-022**: Users MUST be able to set where numbered identifiers start, including those
  built from a pattern, so that separate files of one kind share no identifiers. This MUST
  work from code and from the command line.

### Key Entities

- **File definition**: the ordered fields that make up one kind of file.
- **Field definition**: name, type and how its values are produced.
- **Generated file**: the CSV output of a definition, row count and seed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can define a five-field file and generate it in under 5 minutes.
- **SC-002**: A 100,000-row file with ten fields is generated in under 30 seconds.
- **SC-003**: Repeating a generation with the same inputs gives identical files every time.
- **SC-005**: Every generated file parses with the expected number of rows and columns.

## Assumptions

- The users are developers on this project.
- Identical output is promised for the same Python and library versions, not across
  upgrades.
- The package is in Python, as requested, and is used both directly and from tests.
- Each generation produces one file. Relationships between files are out of scope.
- Fields are generated independently; correlations between fields are out of scope.
- Text values are synthetic and contain no real personal data.
- The intended order is to generate clean data, profile it to write the data contracts,
  then generate fixtures that deviate from them, in a later feature.
- Profiling, contract writing, ingestion, validation and quarantine are later features.
