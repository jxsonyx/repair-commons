# Normalized registry export

A future trusted adapter can produce a bounded sequence of JSON objects, one per
line, for the offline projection. The prototype does not ingest raw network RPC
output. An exporter must attest to its source separately; replay only checks
structure and lifecycle.

Every event has a nonnegative unsigned 32-bit ledger and index, ordered strictly
by the pair. These v0 records can follow a ledger gap. In production, completeness,
network identity, finality and cursor verification belong to the separate adapter.

* issuer: issuer slug and boolean active
* publish: issuer slug and report digest
* attest: issuer slug, report digest, outcome and evidence digest
* withdraw: original issuer slug and report digest

The fixture uses fictional publisher slugs rather than Stellar addresses. The
projection keeps earlier evidence on withdrawal and refuses new observations
about withdrawn reports. Deactivation does not erase evidence or bar withdrawals.
