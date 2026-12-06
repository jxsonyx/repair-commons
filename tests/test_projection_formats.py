import io
import unittest
from unittest.mock import patch

from repaircommons.diff import compare
from repaircommons.bundle import VerifiedBundle
from repaircommons.export import read_events
from repaircommons.projection import Projection, apply, replay
from repaircommons.search import search
from pathlib import Path

F = Path(__file__).resolve().parents[1] / "fixtures" / "demo" / "report.json"
A, B, C = "a" * 64, "b" * 64, "c" * 64


def event(kind, index, **fields):
    return dict(kind=kind, ledger=20, index=index, **fields)


def enrolled():
    return replay([event("issuer", 0, issuer="shop-a", active=True),
                   event("issuer", 1, issuer="shop-b", active=True)])


class ProjectionFormats(unittest.TestCase):

    def test_withdraw_unknown(self):
        with self.assertRaisesRegex(ValueError, "unknown report"):
            apply(enrolled(), event("withdraw", 2, issuer="shop-a", report=A))

    def test_withdraw_keeps_origin_ledger(self):
        state = enrolled()
        apply(state, event("publish", 2, issuer="shop-a", report=A))
        apply(state, dict(event("withdraw", 0, issuer="shop-a", report=A), ledger=42))
        self.assertEqual(state.reports[A].ledger, 20)

    def test_issuer_reactivation(self):
        state = enrolled()
        apply(state, event("issuer", 2, issuer="shop-a", active=False))
        with self.assertRaisesRegex(ValueError, "not enrolled"):
            apply(state, event("publish", 3, issuer="shop-a", report=A))
        apply(state, event("issuer", 3, issuer="shop-a", active=True))
        apply(state, event("publish", 4, issuer="shop-a", report=A))
        self.assertEqual(state.reports[A].publisher, "shop-a")

    def test_issuer_inactive_witness(self):
        state = enrolled()
        apply(state, event("publish", 2, issuer="shop-a", report=A))
        apply(state, event("issuer", 3, issuer="shop-b", active=False))
        with self.assertRaisesRegex(ValueError, "not enrolled"):
            apply(state, event("attest", 4, issuer="shop-b", report=A, evidence=B, outcome="refuted"))

    def test_issuer_flag_type(self):
        with self.assertRaisesRegex(ValueError, "boolean"):
            apply(Projection(), event("issuer", 0, issuer="shop-a", active="false"))

    def test_cursor_absence(self):
        data = event("issuer", 0, issuer="shop-a", active=True)
        data.pop("ledger")
        with self.assertRaisesRegex(ValueError, "position"):
            apply(Projection(), data)

    def test_cursor_negative(self):
        with self.assertRaisesRegex(ValueError, "position"):
            apply(Projection(), event("issuer", -1, issuer="shop-a", active=True))

    def test_cursor_max_ledger(self):
        data = dict(event("issuer", 0, issuer="shop-a", active=True), ledger=2**32 - 1)
        self.assertEqual(replay([data]).last, (2**32 - 1, 0))

    def test_cursor_duplicate_same_ledger(self):
        state = enrolled()
        with self.assertRaisesRegex(ValueError, "did not advance"):
            apply(state, event("publish", 1, issuer="shop-a", report=A))

    def test_event_zero_digests(self):
        with self.assertRaisesRegex(ValueError, "nonzero"):
            apply(enrolled(), event("publish", 2, issuer="shop-a", report="0" * 64))

    def test_event_cross_report_witness(self):
        state = enrolled()
        apply(state, event("publish", 2, issuer="shop-a", report=A))
        apply(state, event("publish", 3, issuer="shop-a", report=B))
        apply(state, event("attest", 4, issuer="shop-b", report=A, evidence=C, outcome="refuted"))
        apply(state, event("attest", 5, issuer="shop-b", report=B, evidence=C, outcome="inconclusive"))
        self.assertEqual(len(state.claims), 2)

    def test_read_final_unterminated_line(self):
        self.assertEqual(list(read_events(io.BytesIO(b'{"source":"fixture"}'))), [{"source": "fixture"}])

    def test_read_crlf_events(self):
        self.assertEqual(list(read_events(io.BytesIO(b'{"sequence":1}\r\n{"sequence":2}\r\n'))),
                         [{"sequence": 1}, {"sequence": 2}])

    def test_read_line_count(self):
        with patch("repaircommons.export.MAX_LINES", 1):
            with self.assertRaisesRegex(ValueError, "line 2"):
                list(read_events(io.BytesIO(b'{}\n{}\n')))

    def test_read_nested_duplicate(self):
        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            list(read_events(io.BytesIO(b'{"meta":{"type":1,"type":2}}\n')))

    def test_search_unfiltered_default(self):
        raw = F.read_bytes()
        self.assertEqual(len(search([raw, raw])), 1)

    def test_search_model_is_exact(self):
        self.assertEqual(search([F.read_bytes()], model="demo-laptop"), ())

    def test_search_deterministic_order(self):
        raw = F.read_bytes()
        other = raw.replace(b"rev-1", b"rev-3")
        self.assertEqual(search([raw, other]), search([other, raw]))

    def test_diff_cross_report_invalid(self):
        with self.assertRaisesRegex(ValueError, "reports differ"):
            compare(VerifiedBundle(A, (C,)), VerifiedBundle(B, (C,)))

    def test_diff_empty_transitions(self):
        delta = compare(VerifiedBundle(A, ()), VerifiedBundle(A, (B,)))
        self.assertEqual((delta.removed, delta.retained, delta.added), ((), (), (B,)))

    def test_diff_unchanged(self):
        bundle = VerifiedBundle(A, (B,))
        delta = compare(bundle, bundle)
        self.assertEqual((delta.removed, delta.retained, delta.added), ((), (B,), ()))
