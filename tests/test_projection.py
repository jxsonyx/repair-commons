import io
import json
import unittest
from pathlib import Path

from repaircommons.audit import report_audit
from repaircommons.export import read_events, summarize
from repaircommons.projection import Projection, apply, replay

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "demo" / "events.jsonl"


def events():
    return list(read_events(io.BytesIO(FIXTURE.read_bytes())))


class ProjectionTests(unittest.TestCase):
    def test_empty_export_reports_no_position(self):
        self.assertIsNone(summarize(io.BytesIO())["last"])

    def test_fixture_preserves_observation_after_withdrawal(self):
        working = events()
        state = replay(working)
        result = report_audit(state, working[2]["report"])
        self.assertTrue(result.withdrawn)
        self.assertEqual(result.inconclusive, 1)

    def test_failed_event_does_not_move_cursor(self):
        working = events()
        state = replay(working[:3])
        last = state.last
        invalid = dict(working[3], issuer=working[2]["issuer"])
        with self.assertRaisesRegex(ValueError, "self attestation"):
            apply(state, invalid)
        self.assertEqual(state.last, last)
        self.assertEqual(state.claims, {})
        apply(state, working[3])

    def test_issuer_status_does_not_change_older_claims(self):
        working = events()
        state = replay(working)
        apply(state, dict(working[1], active=False, index=5))
        self.assertNotIn("fixture-shop-b", state.issuers)
        self.assertEqual(len(state.claims), 1)

    def test_ledger_cursor_rejects_boolean(self):
        state = Projection()
        with self.assertRaisesRegex(ValueError, "ledger position"):
            apply(state, dict(events()[0], ledger=True, index=2))
        self.assertEqual(state.last, (-1, -1))

    def test_duplicate_keys_cannot_masquerade_as_another_action(self):
        stream = io.BytesIO(b'{"kind":"issuer","kind":"withdraw"}\n')
        with self.assertRaisesRegex(ValueError, "line 1"):
            list(read_events(stream))
