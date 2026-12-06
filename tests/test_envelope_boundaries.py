import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from repairctl import canonical_report, commitment
from repaircommons.attestations import canonical_attestation, attestation_commitment
from repaircommons.bundle import verify_bundle
from repaircommons.intake import load_bundle
from repaircommons.manifest import manifest
from repaircommons.bundle import VerifiedBundle

ROOT = Path(__file__).resolve().parents[1] / "fixtures" / "demo"
REPORT = (ROOT / "report.json").read_bytes()
ATTEST = (ROOT / "attestation-demo.json").read_bytes()


def edit(raw, **fields):
    return json.dumps(dict(json.loads(raw), **fields)).encode()


class EnvelopeBoundaries(unittest.TestCase):

    def test_reject_unsupported_report_version(self):
        with self.assertRaisesRegex(ValueError, "unsupported schema"):
            canonical_report(edit(REPORT, schema="repair-commons/report-v1"))

    def test_reject_missing_procedure(self):
        payload = json.loads(REPORT)
        payload.pop("procedure")
        with self.assertRaisesRegex(ValueError, "five v0 fields"):
            canonical_report(json.dumps(payload).encode())

    def test_preserve_revision(self):
        self.assertEqual(json.loads(canonical_report(REPORT))["revision"], "rev-1")

    def test_canonical_delimiters(self):
        clean = canonical_report(REPORT)
        self.assertNotIn(b" ", clean)
        self.assertNotIn(b"\n", clean)
        self.assertEqual(clean, canonical_report(clean))

    def test_report_utf8_errors(self):
        with self.assertRaises(UnicodeDecodeError):
            canonical_report(REPORT.replace(b"rev-1", b"\xff"))

    def test_reject_report_array(self):
        with self.assertRaises(ValueError):
            canonical_report(b"[" + REPORT + b"]")

    def test_exact_byte_budget(self):
        at_limit = REPORT + b" " * (4096 - len(REPORT))
        self.assertEqual(commitment(at_limit), commitment(REPORT))

    def test_reject_slug_with_bad_separator(self):
        with self.assertRaisesRegex(ValueError, "model"):
            canonical_report(edit(REPORT, model="series--variant"))

    def test_allow_maximum_slug_length(self):
        maximum = "model" + "x" * 91
        self.assertEqual(json.loads(canonical_report(edit(REPORT, model=maximum)))["model"], maximum)

    def test_reject_too_long_slug(self):
        with self.assertRaisesRegex(ValueError, "symptom"):
            canonical_report(edit(REPORT, symptom="x" * 97))

    def test_deny_null_procedure(self):
        with self.assertRaisesRegex(ValueError, "procedure"):
            canonical_report(edit(REPORT, procedure=None))

    def test_attestation_stable_order(self):
        fields = dict(reversed(list(json.loads(ATTEST).items())))
        other = json.dumps(fields, indent=4).encode()
        self.assertEqual(attestation_commitment(ATTEST), attestation_commitment(other))

    def test_attestation_outcome_in_digest(self):
        changed = edit(ATTEST, outcome="reproduced")
        self.assertNotEqual(attestation_commitment(ATTEST), attestation_commitment(changed))

    def test_attestation_method_in_digest(self):
        changed = edit(ATTEST, method="alternate-procedure")
        self.assertNotEqual(attestation_commitment(ATTEST), attestation_commitment(changed))

    def test_attestation_unexpected_metadata(self):
        with self.assertRaisesRegex(ValueError, "attestation fields"):
            canonical_attestation(edit(ATTEST, customer="fixture-not-allowed"))

    def test_attestation_version(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            canonical_attestation(edit(ATTEST, schema="repair-commons/attestation-v1"))

    def test_attestation_duplicate_reference(self):
        raw = ATTEST.replace(b'"report":', b'"report": "old", "report":')
        with self.assertRaisesRegex(ValueError, "duplicate field"):
            canonical_attestation(raw)

    def test_attestation_empty_digest(self):
        with self.assertRaisesRegex(ValueError, "report"):
            canonical_attestation(edit(ATTEST, report="0" * 64))

    def test_attestation_uppercase_digest(self):
        with self.assertRaisesRegex(ValueError, "report"):
            canonical_attestation(edit(ATTEST, report="A" * 64))

    def test_attestation_object_outcome(self):
        with self.assertRaisesRegex(ValueError, "outcome"):
            canonical_attestation(edit(ATTEST, outcome={"type": "refuted"}))

    def test_attestation_max_input(self):
        with self.assertRaisesRegex(ValueError, "byte limit"):
            canonical_attestation(ATTEST + b" " * 4096)

    def test_attestation_invalid_method(self):
        with self.assertRaisesRegex(ValueError, "method"):
            canonical_attestation(edit(ATTEST, method="DO NOT USE"))

    def test_bundle_report_only(self):
        bundle = verify_bundle(REPORT, [])
        self.assertEqual(bundle.report, commitment(REPORT))
        self.assertTupleEqual(bundle.attestations, ())

    def test_bundle_order_free(self):
        other = edit(ATTEST, observation="fictional-observation-b")
        self.assertEqual(verify_bundle(REPORT, [ATTEST, other]), verify_bundle(REPORT, [other, ATTEST]))

    def test_bundle_unused_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "report.json").write_bytes(REPORT)
            (root / "unrelated.txt").write_text("do not process")
            self.assertEqual(load_bundle(root), verify_bundle(REPORT, []))

    def test_bundle_missing_report(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "attestation-one.json").write_bytes(ATTEST)
            with self.assertRaisesRegex(ValueError, "regular report"):
                load_bundle(folder)

    def test_bundle_report_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "report.json").mkdir()
            with self.assertRaisesRegex(ValueError, "regular report"):
                load_bundle(folder)

    def test_bundle_attestation_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "report.json").write_bytes(REPORT)
            Path(folder, "attestation-one.json").mkdir()
            with self.assertRaisesRegex(ValueError, "regular files"):
                load_bundle(folder)

    def test_bundle_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "report.json").write_bytes(REPORT)
            (root / "attestation-a.json").touch()
            (root / "attestation-b.json").touch()
            with patch("repaircommons.intake.MAX_ATTESTATIONS", 1):
                with self.assertRaisesRegex(ValueError, "too many"):
                    load_bundle(root)

    def test_manifest_empty_claims(self):
        result = json.loads(manifest(verify_bundle(REPORT, [])))
        self.assertEqual(result["attestations"], [])
        self.assertEqual(result["schema"], "repair-commons/bundle-v0")

    def test_manifest_reject_duplicate(self):
        claim = "b" * 64
        with self.assertRaisesRegex(ValueError, "duplicate attestation"):
            manifest(VerifiedBundle(commitment(REPORT), (claim, claim)))

    def test_manifest_reject_malformed(self):
        with self.assertRaisesRegex(ValueError, "attestation"):
            manifest(VerifiedBundle(commitment(REPORT), ("not-a-digest",)))
