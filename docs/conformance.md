# Testing compatibility

Compare canonical bytes and digests first, then compare lifecycle state.
Use the fixtures from version control. Reports should serialize the same way
regardless of property order or pretty printing. Unexpected fields are rejected
rather than carried into a public signed record. The v0 schema intentionally
does not silently normalize Unicode or double as a free-form evidence store.

For replay conformance, start with the fixture. A conforming implementation
returns two active issuers, one report, one witness claim and one withdrawal.
The final cursor is ledger 100, event index 4. A failed event must not advance
the cursor. Report withdrawal does not erase evidence.

For a public integration, include a test showing whether the source verifies
Stellar network and contract identity, and state explicitly what it cannot verify.
