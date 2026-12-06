import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from repaircommons.attestations import canonical_attestation
from repaircommons.bundle import verify_bundle
from repaircommons.intake import load_bundle

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "demo"
REPORT = (FIXTURE / "report.json").read_bytes()
ATTESTATION = (FIXTURE / "attestation-demo.json").read_bytes()


class NumericAndSemanticTests(unittest.TestCase):
    def test_claim_points_at_correct_report(self):
        altered = REPORT.replace(b"rev-1", b"rev-9")
        with self.assertRaisesRegex(ValueError, "different report"):
            verify_bundle(altered, [ATTESTATION])

    def test_same_attestation_with_new_whitespace_is_duplicate(self):
        alternate = json.dumps(json.loads(ATTESTATION), separators=(",", ":")).encode()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify_bundle(REPORT, [ATTESTATION, alternate])

    def test_unknown_outcome_is_not_interpreted_as_inconclusive(self):
        with self.assertRaisesRegex(ValueError, "outcome"):
            canonical_attestation(ATTESTATION.replace(b"inconclusive", b"verified"))

    def test_valid_bundle_cli_is_machine_readable(self):
        result = subprocess.run(
            [sys.executable, "-m", "repaircommons", "bundle", str(FIXTURE)],
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(json.loads(result.stdout)["report"], load_bundle(FIXTURE).report)

    def test_link_to_outside_file_is_not_followed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "report.json").write_bytes(REPORT)
            (root / "attestation-link.json").symlink_to(FIXTURE / "attestation-demo.json")
            with self.assertRaisesRegex(ValueError, "regular files"):
                load_bundle(root)
