import io
import unittest

from repaircommons.audit import report_audit
from repaircommons.export import read_events, summarize
from repaircommons.projection import Projection, apply, replay

D = "a" * 64
E = "b" * 64
OTHER = "c" * 64


def event(kind, index, **fields):
    return dict(kind=kind, ledger=20, index=index, **fields)


def base():
    return replay([
        event("issuer", 0, issuer="one", active=True),
        event("issuer", 1, issuer="two", active=True),
        event("issuer", 2, issuer="three", active=True),
        event("publish", 3, issuer="one", report=D),
    ])


class ReplayBoundaries(unittest.TestCase):

    def test_reject_cursor_regression(self):
        state = base()
        with self.assertRaisesRegex(ValueError, "did not advance"):
            apply(state, event("issuer", 1, issuer="four", active=True))
        self.assertNotIn("four", state.issuers)

    def test_permit_ledger_transition(self):
        state = base()
        newer = dict(event("issuer", 0, issuer="four", active=True), ledger=21)
        apply(state, newer)
        self.assertEqual(state.last, (21, 0))

    def test_reject_nonobject_event(self):
        with self.assertRaisesRegex(ValueError, "object"):
            apply(Projection(), "issuer")

    def test_reject_unknown_event(self):
        with self.assertRaisesRegex(ValueError, "unknown event"):
            apply(Projection(), event("rewrite-history", 0))

    def test_reject_indices_beyond_uint32(self):
        with self.assertRaisesRegex(ValueError, "ledger position"):
            apply(Projection(), event("issuer", 1 << 32, issuer="one", active=True))

    def test_accept_ledger_gaps(self):
        state = base()
        apply(state, dict(event("issuer", 0, issuer="four", active=True), ledger=99))
        self.assertEqual(state.last, (99, 0))

    def test_reject_hidden_extension_on_enrollment(self):
        invalid = event("issuer", 0, issuer="one", active=True, internal_id="x")
        with self.assertRaisesRegex(ValueError, "invalid fields"):
            apply(Projection(), invalid)

    def test_reject_unenrolled_publishers(self):
        state = base()
        with self.assertRaisesRegex(ValueError, "not enrolled"):
            apply(state, event("publish", 4, issuer="outsider", report=OTHER))
        self.assertNotIn(OTHER, state.reports)

    def test_reject_duplicate_publication(self):
        state = base()
        with self.assertRaisesRegex(ValueError, "duplicate report"):
            apply(state, event("publish", 4, issuer="two", report=D))
        self.assertEqual(state.reports[D].publisher, "one")

    def test_reject_third_party_withdrawal(self):
        state = base()
        with self.assertRaisesRegex(ValueError, "withdrawal not allowed"):
            apply(state, event("withdraw", 4, issuer="two", report=D))
        self.assertFalse(state.reports[D].withdrawn)

    def test_permit_withdrawal_by_deactivated_author(self):
        state = base()
        apply(state, event("issuer", 4, issuer="one", active=False))
        apply(state, event("withdraw", 5, issuer="one", report=D))
        self.assertTrue(state.reports[D].withdrawn)

    def test_reject_repeated_withdrawal(self):
        state = base()
        apply(state, event("withdraw", 4, issuer="one", report=D))
        with self.assertRaisesRegex(ValueError, "withdrawal not allowed"):
            apply(state, event("withdraw", 5, issuer="one", report=D))
        self.assertEqual(state.last, (20, 4))

    def test_reject_claim_after_withdrawal(self):
        state = base()
        apply(state, event("withdraw", 4, issuer="one", report=D))
        with self.assertRaisesRegex(ValueError, "not active"):
            apply(state, event("attest", 5, issuer="two", report=D, outcome="refuted", evidence=E))
        self.assertFalse(state.claims)

    def test_reject_claim_before_report(self):
        state = base()
        with self.assertRaisesRegex(ValueError, "not active"):
            apply(state, event("attest", 4, issuer="two", report=OTHER, outcome="refuted", evidence=E))

    def test_preserve_independent_disagreement(self):
        state = base()
        apply(state, event("attest", 4, issuer="two", report=D, outcome="reproduced", evidence=E))
        apply(state, event("attest", 5, issuer="three", report=D, outcome="refuted", evidence=OTHER))
        summary = report_audit(state, D)
        self.assertTrue(summary.disputed)
        self.assertEqual((summary.reproduced, summary.refuted), (1, 1))

    def test_preserve_first_claim(self):
        state = base()
        apply(state, event("attest", 4, issuer="two", report=D, outcome="refuted", evidence=E))
        with self.assertRaisesRegex(ValueError, "duplicate claim"):
            apply(state, event("attest", 5, issuer="two", report=D, outcome="reproduced", evidence=OTHER))
        self.assertEqual(state.claims[(D, "two")], ("refuted", E))

    def test_audit_unknown_report(self):
        self.assertIsNone(report_audit(base(), OTHER))
        self.assertEqual(report_audit(base(), D).reproduced, 0)

    def test_audit_publisher_status_independently(self):
        state = base()
        apply(state, event("issuer", 4, issuer="one", active=False))
        summary = report_audit(state, D)
        self.assertFalse(summary.withdrawn)
        self.assertFalse(summary.issuer_active)

    def test_reject_line_beyond_budget(self):
        with self.assertRaisesRegex(ValueError, "exceeds limit"):
            list(read_events(io.BytesIO(b" " * 4097)))

    def test_locate_second_bad_record(self):
        stream = read_events(io.BytesIO(b'{"event":"ok"}\n{bad json}\n'))
        self.assertEqual(next(stream), {"event": "ok"})
        with self.assertRaisesRegex(ValueError, "line 2"):
            next(stream)
