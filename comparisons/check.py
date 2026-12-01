"""Run the reference implementation and compare its full public table, allowing numerical roundoff."""

import csv
import subprocess
import sys
from io import StringIO
from math import isclose
from pathlib import Path


def equal(a, b):
    if a == b:
        return True
    try:
        return isclose(float(a), float(b), rel_tol=1e-8, abs_tol=1e-8)
    except ValueError:
        return False


def main():
    current = subprocess.check_output(
        [sys.executable, "-m", "comparisons.benchmark"], text=True
    )
    actual = list(csv.reader(StringIO(current)))
    with Path("comparisons/results.csv").open() as source:
        expected = list(csv.reader(source))
    if not expected or actual[:1] != expected[:1] or len(actual) != len(expected):
        raise ValueError("Comparison schema or number of rows changed")
    for index, (a, b) in enumerate(zip(actual[1:], expected[1:], strict=True), 2):
        if len(a) != len(b) or any(not equal(x, y) for x, y in zip(a, b, strict=True)):
            raise ValueError(f"Row {index}: observed {a}; reference {b}")
    print(f"Reproduced {len(expected) - 1} reference rows.")


if __name__ == "__main__":
    main()
