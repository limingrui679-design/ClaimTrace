"""Replay every published allocation and verify numerical edge cases and estimator support."""

from pathlib import Path
import math
import gzip
import hashlib
import json
import tempfile
from prepare import OUT, compare
from study import run, evaluate, stratify

for name, digest in json.loads((OUT / "extract-hashes.json").read_text()).items():
    actual = hashlib.sha256(gzip.decompress((OUT / name).read_bytes())).hexdigest()
    assert actual == digest, name

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    run(p)
    for f in p.iterdir():
        # CSV floats can differ in the last binary place between Python versions.
        if f.suffix == ".csv":
            import csv

            with f.open(newline="") as a, (OUT / f.name).open(newline="") as b:
                aa = list(csv.reader(a))
                bb = list(csv.reader(b))
            assert len(aa) == len(bb)
            for ar, br in zip(aa, bb):
                assert len(ar) == len(br)
                for x, y in zip(ar, br):
                    if x == y:
                        continue
                    assert math.isclose(
                        float(x), float(y), rel_tol=1e-10, abs_tol=1e-9
                    ), (f.name, x, y)
        else:
            assert f.read_bytes() == (OUT / f.name).read_bytes(), f.name
r = [{"declared_high": v, "agency": "A"} for v in ["yes", "yes", "no", "no"]]
row, _, p = evaluate(r, [], {"A": [0, 1, 2, 3]}, {"A": 2}, 123)
assert (
    row["expected_high"] == 1
    and abs(row["yield_sd"] ** 2 - 1 / 3) < 1e-12
    and p == [0.5] * 4
)
assert stratify({"x": 2, "y": 3}, 4) == {"x": 2, "y": 2}
x = {
    "stage": "deployed",
    "tokens": {"medical"},
    "groups": ["patients"],
    "pii": "yes",
    "flag": "High-impact",
}
a = compare(x, None, "unmatched")
x["flag"] = "Not High-impact"
assert a == compare(x, None, "unmatched")
print(
    "Reproduced 18 policy choices, 600 seeded queue entries and six analytic vs 1,000-draw checks."
)
