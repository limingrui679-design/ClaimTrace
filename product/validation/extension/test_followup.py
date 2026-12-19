"""Offline, synthetic counterexamples for the frozen disclosure replay."""

import csv
import io
import json
import sys
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import experiment as replay


def entry(agency, title, identifier=""):
    return {
        "agency": agency,
        "agency_name": "Agency " + agency,
        "id": identifier,
        "use_case_name": title,
        "agency_bureau": "Office",
        "problem_solved": "One, two\nthree",
        "benefits": "Distinctive text",
        "is_high_impact": "",
    }


def encode(rows, *, flip=False):
    stream = io.StringIO(newline="")
    columns = list(rows[0])
    if flip:
        columns.reverse()
    csv_rows = csv.DictWriter(stream, fieldnames=columns)
    csv_rows.writeheader()
    csv_rows.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


class Followup(unittest.TestCase):
    def setUp(self):
        # Two absent IDs, one nonempty ID and a larger group. No real records.
        self.rows = [entry("A", "first"), entry("A", "second"), entry("B", "third", "case")]
        self.rows.extend(entry("C", str(i), str(i)) for i in range(423))
        self.marks = {i: replay.fingerprint(r) for i, r in enumerate(self.rows)}
        self.queues = {"Flat Score": {0, 2}, "Flat Influence": {1}}
        self.baseline = encode(self.rows)
        pin = patch.object(replay, "BASE", replay.digest(self.baseline))
        pin.start()
        self.addCleanup(pin.stop)
        self.a, self.b, self.c = [
            dict(r, is_high_impact=v)
            for r, v in zip(
                self.rows[:3], ("High-impact", "Not High-impact", "a) High-impact"), strict=True
            )
        ]

    def check(self, payload, **kw):
        return replay.future(
            payload, self.marks, self.rows, self.queues, baseline=self.baseline, **kw
        )

    def test_baseline_and_digest_guards(self):
        base = self.check(self.baseline)
        self.assertEqual(base["input_status"], "unchanged_baseline")
        self.assertEqual(base["matched_labels"], 0)
        self.assertEqual(base["scored_groups"], {})
        raw = encode([self.a, self.b])
        with self.assertRaisesRegex(ValueError, "requires --baseline"):
            replay.future(raw, self.marks, self.rows, self.queues)
        with self.assertRaisesRegex(ValueError, "Original 2025"):
            replay.future(raw, self.marks, self.rows, self.queues, baseline=raw)
        with self.assertRaisesRegex(ValueError, "Follow-up SHA"):
            self.check(raw, expected_sha256="0" * 64)
        result = self.check(raw, expected_sha256=replay.digest(raw))
        self.assertTrue(result["expected_sha256_checked"])
        self.assertEqual(result["input_status"], "candidate_only")

    def test_partial_rows_reordering_and_no_reallocation(self):
        first = self.check(encode([self.c, self.a]))
        self.assertEqual(first["matched_labels"], 2)
        self.assertEqual(set(first["scored_groups"]), {"B"})
        self.assertEqual(first["unscored_groups"]["A"]["reasons"], {"no_exact_match": 1})
        complete = self.check(encode([self.a, self.b, self.c]))
        shuffled = self.check(encode([self.c, self.b, self.a], flip=True))
        self.assertEqual(complete["scored_groups"], shuffled["scored_groups"])
        self.assertEqual(complete["scored_groups"]["B"], first["scored_groups"]["B"])
        self.assertEqual(
            complete["scored_groups"]["A"]["found"], {"Flat Score": 1, "Flat Influence": 0}
        )
        self.assertNotIn("Distinctive text", json.dumps(complete))

    def test_original_and_recoded_labels_only(self):
        choices = {
            "a) High-impact": 1,
            "High-impact": 1,
            "b) Presumed high-impact, but determined not high impact": 0,
            "Presumed High-Impact, but Not High-impact": 0,
            "c) Not high-impact": 0,
            "Not High-impact": 0,
        }
        for label, high in choices.items():
            with self.subTest(label=label):
                trial = self.check(encode([dict(self.c, is_high_impact=label)]))
                self.assertEqual(trial["scored_groups"]["B"]["high"], high)
        for label, reason in [
            ("", "blank"),
            ("Potentially high-impact", "unknown_category"),
            ("High-Impact", "unknown_category"),
            ("No", "unknown_category"),
        ]:
            result = self.check(encode([dict(self.c, is_high_impact=label)]))
            self.assertEqual(result["unscored_groups"]["B"]["reasons"], {reason: 1})

    def test_ambiguous_or_changed_identity(self):
        for rows, reason in (
            ([self.c, self.c], "duplicate_fingerprint"),
            ([self.c, dict(self.c, is_high_impact="Not High-impact")], "duplicate_fingerprint"),
            ([self.c, dict(self.c, benefits="Different")], "conflicting_source_id"),
            ([self.c, dict(self.c, id=" CASE ", benefits="Different")], "conflicting_source_id"),
            ([dict(self.c, problem_solved="Rewritten")], "changed_identity"),
            ([dict(self.c, agency_bureau="Transferred")], "bureau_changed"),
            ([dict(self.c, agency_name="Renamed")], "agency_name_changed"),
        ):
            trial = self.check(encode(rows))
            self.assertNotIn("B", trial["scored_groups"])
            self.assertEqual(trial["unscored_groups"]["B"]["reasons"], {reason: 1})
        # A nonempty ID is scoped to its own agency. No ID means no ID-based linkage.
        trial = self.check(
            encode([self.c, dict(self.c, agency="X"), self.a, dict(self.b, agency_bureau="")])
        )
        self.assertEqual(set(trial["scored_groups"]), {"B"})
        self.assertEqual(trial["unscored_groups"]["A"]["reasons"], {"bureau_changed": 1})

    def test_unkeyed_case_acquires_an_identifier(self):
        rekeyed = dict(self.a, id="fresh", is_high_impact="Not High-impact")
        for records, reason in (
            ([self.a, self.b, rekeyed], "conflicting_rekey"),
            ([self.b, rekeyed], "new_source_id"),
        ):
            trial = self.check(encode(records))
            self.assertEqual(trial["matched_labels"], 1)
            self.assertEqual(trial["unscored_groups"]["A"]["reasons"], {reason: 1})
            self.assertEqual(trial["scored_groups"], {})

    def test_invalid_csv_cannot_score(self):
        good = encode([self.c])
        header, row = good.split(b"\r\n", 1)
        for trial in (
            b"",
            header,
            b"unexpected\n",
            b"\xff",
            header + b",is_high_impact\r\n" + row[:-2] + b",Not High-impact\r\n",
            header + b"\r\n" + row[:-2] + b",trailing\r\n",
            header + b"\r\n" + row.rsplit(b",", 1)[0] + b"\r\n",
            good.replace(b"agency_bureau", b"office"),
            good.replace(b"is_high_impact", b"status"),
            good.replace(b"Office", b"Off\x00ice"),
            good + b'"truncated',
        ):
            with self.assertRaises(ValueError):
                self.check(trial)

    def test_read_only_followup_and_pinned_queue(self):
        root = replay.HERE.parents[2]
        argv = ["experiment.py", "--root", str(root), "--followup", str(replay.HERE / "frozen.csv")]
        output = io.StringIO()
        with (
            patch.object(sys, "argv", argv),
            patch.object(sys, "dont_write_bytecode", True),
            patch.object(Path, "write_bytes", side_effect=AssertionError("unexpected write")),
            patch.object(Path, "write_text", side_effect=AssertionError("unexpected write")),
            patch.object(replay, "future", return_value={"test": True}) as score,
            redirect_stdout(output),
            redirect_stderr(io.StringIO()),
        ):
            replay.main()
            self.assertEqual(json.loads(output.getvalue()), {"test": True})
            with patch.object(replay, "QUEUE", "0" * 64), self.assertRaises(SystemExit):
                replay.main()
            score.assert_called_once()


class PublishedReceipt(unittest.TestCase):
    def test_baseline_has_no_new_labels_and_accounts_for_every_frozen_case(self):
        receipt = json.loads((replay.HERE / "followup_baseline.json").read_text(encoding="utf-8"))
        with (replay.HERE / "frozen.csv").open(encoding="utf-8", newline="") as stream:
            counts = Counter(row["agency"] for row in csv.DictReader(stream))
        self.assertEqual(receipt["sha256"], replay.BASE)
        self.assertEqual(receipt["baseline_sha256"], replay.BASE)
        self.assertEqual(receipt["queue_sha256"], replay.QUEUE)
        self.assertEqual(receipt["input_status"], "unchanged_baseline")
        self.assertIs(receipt["expected_sha256_checked"], True)
        self.assertEqual(receipt["matched_labels"], 0)
        self.assertEqual(receipt["scored_groups"], {})
        self.assertEqual(receipt["unscored_groups"], {
            agency: {"n": count, "matched_labels": 0, "reasons": {"blank": count}}
            for agency, count in counts.items()
        })


if __name__ == "__main__":
    unittest.main()
