import json
import unittest
from pathlib import Path

from repaircommons.bundle import VerifiedBundle
from repaircommons.diff import compare
from repaircommons.manifest import fingerprint
from repaircommons.search import search

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "demo" / "report.json"


class OfflineToolsTests(unittest.TestCase):
    def test_revision_filter_has_no_cross_revision_results(self):
        original = FIXTURE.read_bytes()
        later = original.replace(b"rev-1", b"rev-2")
        results = search([original, later, original], model="demo-laptop-42", revision="rev-2")
        self.assertEqual([row.revision for row in results], ["rev-2"])

    def test_claim_diff_is_directional(self):
        report, a, b, c = ("a" * 64, "b" * 64, "c" * 64, "d" * 64)
        result = compare(VerifiedBundle(report, (a, b)), VerifiedBundle(report, (b, c)))
        self.assertEqual((result.removed, result.retained, result.added), ((a,), (b,), (c,)))

    def test_manifest_fingerprint_is_order_independent(self):
        report, a, b = ("a" * 64, "b" * 64, "c" * 64)
        self.assertEqual(fingerprint(VerifiedBundle(report, (a, b))),
                         fingerprint(VerifiedBundle(report, (b, a))))
