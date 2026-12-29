# Feature Specification: Fake CSV Generator

**Feature Branch**: `001-fake-csv-generator`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "Before we start any pipeline ingestion, let's make a python package that lets us generate fake CSV files to use as ingestion files for this project, but also as test fixtures for our data pipeline. We should be able to specify the fields included in the files, and then the likely distribution of the data and any presence of outliers for numerical data. We should also be able to induce typos or weird characters at a certain rate within the files for non-numerical fields."

## Clarifications

### Session 2026-12-29

- Q: What kind of content should the generated text fields contain? → A: Built-in realistic
  kinds plus custom patterns.
- Q: How should the list of injected defects be delivered? → A: Returned to the calling code
  and saved as a separate file, by default next to the CSV, in a location that can be changed.
- Q: How should you be able to run the generator outside of a test? → A: From Python code and
  from a command line.
- Q: What should count as an "unusual character" in a text value? → A: Valid but troublesome
  characters only; no invalid bytes.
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
5. **Given** a file generated with defects, **When** generation finishes, **Then** the caller
   receives the defect report and the same report is saved apart from the CSV.
6. **Given** a text field set to email address and another set to the pattern `ORD-#####`,
   **When** a file is generated, **Then** every clean value has that form.
7. **Given** a definition with no defect settings, **When** a file is generated, **Then** it
   is clean: no missing values, duplicate identifiers or other injected defects.
8. **Given** two clean files of one definition whose identifier ranges do not overlap,
   **When** both are generated, **Then** no identifier appears in both.
9. **Given** a stored definition, **When** a file is generated from the command line,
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

### User Story 3 - Numeric outliers (Priority: P3)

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

---

### User Story 4 - Typos and unusual characters (Priority: P4)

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

### User Story 5 - Missing values, duplicates and wrong columns (Priority: P5)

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

---

### Edge Cases

- Zero rows requested: the file contains only the header.
- A rate of 0 injects nothing; a rate of 1 affects every value; a rate outside 0 to 1 is
  rejected.
- A rate that does not give a whole number of rows is rounded to the nearest whole number.
- A non-zero rate that rounds to no rows is reported, not silently ignored.
- A value too short to take a typo (for example, one character) is still visibly changed.
- Injected characters include delimiters, quotes and line breaks, which must be escaped so
  that rows and columns stay intact.
- A value receives at most one injected defect. Rates on one field that add up to more
  than 1 are rejected.
- An outlier setting that cannot be met within a field's hard limits is rejected, as are
  limits that leave the distribution no realistic chance of producing a value.
- An out-of-limits rate on a field with no hard limit is rejected.
- A pattern that cannot produce enough unique identifiers for the requested rows is
  rejected.
- A structural fault naming a column that does not exist, or adding one that already does,
  is rejected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to define an ordered list of fields, each with a name and a
  type: whole number, decimal, text, category, date, date-time, true/false or identifier.
- **FR-002**: Users MUST be able to set how values are distributed: for numbers at least
  uniform, normal and skewed, with optional hard limits; for categories, the allowed values and
  their relative frequencies; for dates, a range.
- **FR-017**: Users MUST be able to give a numeric field a hard minimum, maximum or both,
  including "never negative". No clean value or outlier may break it; only the
  out-of-limits defect (FR-018) may. The
  limit MUST NOT be met by moving out-of-range values onto the boundary.
- **FR-018**: Users MUST be able to set, per numeric field with a hard limit, an
  out-of-limits rate. That share of values MUST break a limit and MUST be reported as its
  own defect kind, separate from outliers.
- **FR-019**: Users MUST be able to choose what a text field contains: a built-in realistic
  kind (at least person name, email address, street address and company name) or a custom
  pattern of fixed characters, digits and letters, such as `ORD-#####`. Identifier fields
  MUST also accept a custom pattern.
- **FR-003**: Users MUST be able to choose the number of rows and where the file is written.
- **FR-020**: Users MUST be able to generate a file from a command line by giving a stored
  definition, a row count, an output location and optionally a seed. The result MUST be
  identical to generating it from code with the same inputs.
- **FR-021**: Unusual characters MUST be valid text that commonly causes trouble: accented
  and non-Latin letters, emoji, invisible and control characters, and stray quotes,
  delimiters and line breaks. Files MUST remain valid UTF-8.
- **FR-022**: Users MUST be able to set where numbered identifiers start, including those
  built from a pattern, so that separate files of one kind share no identifiers. This MUST
  work from code and from the command line.
- **FR-004**: The system MUST produce a standard CSV file with a header row, correct quoting
  and UTF-8 encoding.
- **FR-005**: The system MUST produce identical output for the same definition, row count
  and seed, and MUST report the seed it used when none was given.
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
- **FR-010**: The system MUST reject an invalid definition before writing anything.
- **FR-011**: Definitions MUST be storable in version-controlled files and also usable
  directly from test code.
- **FR-012**: Field definitions MUST use the generator's own format and MUST NOT require a
  data contract.
- **FR-013**: Users MUST be able to set a missing-value rate for any field and a duplicate
  rate for identifier fields.
- **FR-014**: Users MUST be able to request files with a missing, extra or renamed column.
- **FR-015**: All defects MUST be off unless requested, and identifiers MUST be unique in
  clean data.
- **FR-016**: Users MUST be able to add defects to a definition so that, with the same seed,
  the result differs from the clean file only where defects were injected.

### Key Entities

- **File definition**: the ordered fields that make up one kind of file.
- **Field definition**: name, type, distribution and optional defect settings.
- **Generated file**: the CSV output of a definition, row count and seed.
- **Defect record**: one injected defect: kind, field, and where it applies to a
  value, the row, original value and injected value.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can define a five-field file and generate it in under 5 minutes.
- **SC-002**: A 100,000-row file with ten fields is generated in under 30 seconds.
- **SC-003**: Repeating a generation with the same inputs gives identical files every time.
- **SC-004**: Every injected defect appears in the defect report, and no unreported value
  differs from the clean data for the same seed.
- **SC-005**: Every generated file, including corrupted ones, parses with the expected
  number of rows and columns unless a structural fault was requested.

## Assumptions

- The users are developers on this project.
- The package is in Python, as requested, and is used both directly and from tests.
- Each generation produces one file. Relationships between files, including duplicates that
  repeat an earlier file's identifiers, are out of scope.
- Fields are generated independently; correlations between fields are out of scope.
- Text values are synthetic and contain no real personal data.
- The intended order is to generate clean data, profile it to write the data contracts,
  then generate fixtures that deviate from them.
- Profiling, contract writing, ingestion, validation and quarantine are later features.
