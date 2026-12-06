import json
import subprocess
import sys
import unittest
from pathlib import Path

from repairctl import canonical_report, commitment

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "fixtures" / "report.json"
VECTOR = (ROOT / "fixtures" / "report.sha256").read_text().strip()


class CommitmentTests(unittest.TestCase):
    def test_stable_known_vector(self):
        report = REPORT.read_bytes()
        self.assertEqual(commitment(report), VECTOR)
        equivalent = json.dumps(dict(reversed(list(json.loads(report).items()))))
        self.assertEqual(commitment(equivalent.encode()), VECTOR)

    def test_mutation_changes_digest(self):
        self.assertNotEqual(commitment(REPORT.read_bytes().replace(b"rev-1", b"rev-2")), VECTOR)

    def test_invalid_payloads(self):
        report = REPORT.read_bytes()
        for raw in [
            report.replace(b'"model":', b'"model":"same","model":'),
            report.replace(b'"model"', b'"customer"'),
            report.replace(b'"rev-1"', b'1'),
            report.replace(b"rev-1", "rév-1".encode()),
            b" " * 4097,
            b"null",
        ]:
            with self.subTest(raw=raw[:100]), self.assertRaises(ValueError):
                canonical_report(raw)

    def test_cli(self):
        def check(digest):
            return subprocess.run(
                [sys.executable, str(ROOT / "repairctl.py"), "verify", str(REPORT), digest],
                capture_output=True, text=True,
            )
        self.assertEqual(check(VECTOR).returncode, 0)
        self.assertEqual(check("0" * 64).returncode, 1)
        self.assertEqual(check("not-a-digest").returncode, 2)
