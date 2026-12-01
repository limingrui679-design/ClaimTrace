"""Reconcile the two released OMB snapshots independently by structural pandas alignment."""

from pathlib import Path

import pandas as pd


def measure():
    folder = Path("public/research/federal-oversight")
    old, new = [
        pd.read_csv(
            folder / f"snapshot-{year}.csv.gz", dtype=str, keep_default_na=False
        ).set_index("key", verify_integrity=True)
        for year in (2024, 2025)
    ]
    shared = old.index.intersection(new.index)
    changed = (old.loc[shared] != new.loc[shared]).any(axis=1)
    observed = {
        "added": len(new.index.difference(old.index)),
        "removed": len(old.index.difference(new.index)),
        "changed": int(changed.sum()),
        "stable": int((~changed).sum()),
    }
    target = {"added": 2537, "removed": 1084, "changed": 1019, "stable": 30}
    if observed != target:
        raise ValueError((observed, target))
    frame = pd.read_csv(folder / "frame.csv.gz", dtype=str, keep_default_na=False)
    rows = [
        ["snapshot diff", key, value, target[key]] for key, value in observed.items()
    ]
    for (link, status), group in frame.groupby(["link", "declared_high"]):
        rows.append(["oversight frame", f"{link} / declared {status}", len(group), ""])
    return ["comparison", "category", "records", "published_native_count"], rows


if __name__ == "__main__":
    import csv
    import sys

    columns, records = measure()
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(columns)
    output.writerows(records)
