"""The fakecsv command line."""

import argparse
import sys

from .definition import DefinitionError, load_definition
from .generate import generate


def main(argv: list[str] | None = None) -> int:
    """Run the fakecsv command line.

    Args:
        argv: Arguments, or None for those of the process

    Returns:
        The exit code
    """
    parser = argparse.ArgumentParser(
        prog="fakecsv", description="Generate a fake CSV file from a definition."
    )
    parser.add_argument("definition", help="TOML definition file")
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--out", required=True, help="CSV file to write")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--id-start", type=int, default=1)
    arguments = parser.parse_args(argv)

    try:
        definition = load_definition(arguments.definition)
    except (DefinitionError, OSError) as error:
        return _fail(error, 2)
    try:
        result = generate(
            definition,
            arguments.rows,
            arguments.out,
            seed=arguments.seed,
            id_start=arguments.id_start,
        )
    except DefinitionError as error:
        return _fail(error, 2)
    except OSError as error:
        return _fail(f"cannot write {arguments.out}: {error}", 1)
    print(f"seed: {result.seed}")
    print(f"path: {result.path}")
    return 0


def _fail(message: object, code: int) -> int:
    """Report an error on standard error.

    Args:
        message: What went wrong
        code: The exit code

    Returns:
        The exit code
    """
    print(f"fakecsv: {message}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
