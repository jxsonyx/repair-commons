import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from repaircommons.bundle import VerifiedBundle
from repaircommons.catalog import read_catalog, search_catalog
from repaircommons.compat import categorize
from repaircommons.export import read_events
from repaircommons.findings import findings
from repaircommons.history import timeline
from repaircommons.intake import load_bundle
from repaircommons.problems import classify
from repaircommons.projection import replay
from repaircommons.verification import reconcile

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
DEMO = FIXTURES / "demo"
CATALOG = FIXTURES / "catalog"


def events():
    return list(read_events(io.BytesIO((DEMO / "events.jsonl").read_bytes())))


def run(*args):
    return subprocess.run([sys.executable, "-m", "repaircommons", *map(str, args)],
                          text=True, capture_output=True)


class IntegrationContracts(unittest.TestCase):

    def test_reconcile_anchored(self):
        bundle = load_bundle(DEMO)
        summary = reconcile(replay(events()), bundle)
        self.assertTrue(summary.published)
        self.assertEqual(summary.anchored, bundle.attestations)

    def test_reconcile_withdrawn(self):
        summary = reconcile(replay(events()), load_bundle(DEMO))
        self.assertTrue(summary.withdrawn)
        self.assertFalse(summary.unavailable)

    def test_reconcile_missing(self):
        bundle = load_bundle(DEMO)
        summary = reconcile(replay(events()), VerifiedBundle(bundle.report, ()))
        self.assertEqual(summary.unavailable, bundle.attestations)
        self.assertFalse(summary.anchored)

    def test_reconcile_unanchored(self):
        bundle = load_bundle(DEMO)
        new_proof = "f" * 64
        summary = reconcile(replay(events()), VerifiedBundle(bundle.report, (*bundle.attestations, new_proof)))
        self.assertEqual(summary.unanchored, (new_proof,))

    def test_reconcile_unknown_publication(self):
        summary = reconcile(replay(events()), VerifiedBundle("e" * 64, ()))
        self.assertFalse(summary.published)
        self.assertFalse(summary.withdrawn)

    def test_findings_witness_and_hash(self):
        bundle = load_bundle(DEMO)
        rows = findings(replay(events()), bundle.report)
        self.assertEqual(rows[0].issuer, "fixture-shop-b")
        self.assertEqual(rows[0].evidence, bundle.attestations[0])
        self.assertEqual(rows[0].outcome, "inconclusive")

    def test_findings_deactivated(self):
        source = events()
        source.append(dict(source[1], active=False, index=5))
        self.assertFalse(findings(replay(source), load_bundle(DEMO).report)[0].issuer_active)

    def test_findings_unknown(self):
        self.assertTupleEqual(findings(replay(events()), "f" * 64), ())

    def test_findings_reject_bad_identifier(self):
        with self.assertRaisesRegex(ValueError, "report"):
            findings(replay(events()), "")

    def test_timeline_event_order(self):
        trace = timeline(events(), load_bundle(DEMO).report)
        self.assertEqual([entry.kind for entry in trace], ["publish", "attest", "withdraw"])
        self.assertEqual([entry.index for entry in trace], [2, 3, 4])

    def test_timeline_optional_outcomes(self):
        trace = timeline(events(), load_bundle(DEMO).report)
        self.assertEqual([entry.outcome for entry in trace], [None, "inconclusive", None])

    def test_timeline_reject_corrupt_export(self):
        source = events()
        source[0], source[1] = source[1], source[0]
        with self.assertRaisesRegex(ValueError, "did not advance"):
            timeline(source, load_bundle(DEMO).report)

    def test_timeline_unrelated_report(self):
        self.assertEqual(timeline(events(), "f" * 64), ())

    def test_compat_fixed_not_verified(self):
        result = categorize({"product_category":"Laptop", "repair_status":"Fixed"})
        self.assertEqual(result.disposition, "reported-fixed")

    def test_compat_disallow_partial_match(self):
        result = categorize({"product_category":"Laptop accessory", "repair_status":"Fixed"})
        self.assertEqual(result.category, "other")

    def test_compat_missing_values(self):
        result = categorize({})
        self.assertEqual((result.category, result.disposition), ("other", "unknown"))

    def test_compat_unknown_status(self):
        result = categorize({"repair_status":"custom private details"})
        self.assertEqual(result.disposition, "unknown")

    def test_compat_scalar_input(self):
        with self.assertRaisesRegex(ValueError, "repair record"):
            categorize(["Laptop"])

    def test_compat_unhashable_values(self):
        result = categorize({"product_category":{"label":"Laptop"},"repair_status":[]})
        self.assertEqual((result.category, result.disposition), ("other", "unknown"))

    def test_catalog_shallow(self):
        with tempfile.TemporaryDirectory() as folder:
            other = Path(folder, "unrelated")
            other.mkdir()
            (other / "report-private.json").write_bytes(b"invalid")
            self.assertTupleEqual(read_catalog(folder), ())

    def test_catalog_order(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "report-z.json").write_bytes(b"2")
            (root / "report-a.json").write_bytes(b"1")
            self.assertEqual(read_catalog(root), (b"1", b"2"))

    def test_catalog_dir_required(self):
        with self.assertRaisesRegex(ValueError, "catalog directory"):
            read_catalog(DEMO / "report.json")

    def test_catalog_bad_record_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "report-invalid.json").write_bytes(b"[]")
            with self.assertRaises(ValueError):
                search_catalog(folder)

    def test_catalog_ands_filters(self):
        result = search_catalog(CATALOG, revision="rev-1", symptom="no-external-display")
        self.assertTupleEqual(result, ())

    def test_catalog_empty_is_success(self):
        result = run("search", CATALOG, "--revision", "does-not-exist")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), [])

    def test_catalog_bad_filter_is_failure(self):
        result = run("search", CATALOG, "--model", "DEMO-LAPTOP-42")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_cli_missing_path_redaction(self):
        result = run("--json-errors", "bundle", "/nonexistent/fixture-private-dir")
        self.assertNotIn("fixture-private-dir", result.stderr)
        self.assertEqual(json.loads(result.stderr)["code"], "missing-input")

    def test_cli_permission_code(self):
        safe = classify(PermissionError("fixture-private-dir"))
        self.assertEqual(json.loads(safe.json())["code"], "unreadable-input")
        self.assertNotIn("fixture-private-dir", safe.json())

    def test_cli_malformed_event_code(self):
        with tempfile.TemporaryDirectory() as folder:
            event_file = Path(folder) / "events.jsonl"
            event_file.write_bytes(b"not-json")
            result = run("--json-errors", "replay", event_file)
            self.assertEqual(json.loads(result.stderr)["code"], "invalid-input")

    def test_cli_replay_withdrawn_counter(self):
        result = run("replay", DEMO / "events.jsonl")
        data = json.loads(result.stdout)
        self.assertEqual((data["withdrawn"], data["reports"], data["claims"]), (1, 1, 1))

    def test_cli_stdout_machine_data(self):
        result = run("--json-errors", "bundle", DEMO)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout)["report"], load_bundle(DEMO).report)

    def test_cli_requires_subcommand(self):
        result = run()
        self.assertEqual(result.returncode, 2)
        self.assertIn("required", result.stderr)
