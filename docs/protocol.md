# Repair Commons v0

## Roles and lifecycle

An operator bootstraps an experimental network and enrolls publishers by Stellar
address. Each enrolled publisher can publish a SHA-256 commitment to a report.
Another enrolled publisher can append a single reproduction, refutation, or
inconclusive outcome for that report, with a commitment to its own evidence.
The original publisher can withdraw a report; earlier records are not erased.
Deactivating a publisher blocks new claims without silently deleting older ones.
A stale or withdrawn report is not a recommendation.

Each report is keyed by its digest. Fixtures use invented model names. Clients
must verify retrieved evidence against the digest, reserve separate treatment
for unsafe products, and never conflate account count with verified independence.

## Evidence boundaries

On chain: digests, owning addresses, outcomes, lifecycle and ledger order.
Off chain: canonical reports, exact model/region/revision identifiers, documentation
and licensing, translations, search, access controls and evidence availability.
Never include customer identifiers, serial numbers, or private images in public
packages; hashing a predictable identifier does not anonymize it. Files should
be scrubbed and consent checked before publication. A hash is not evidence storage.

Report digest is SHA-256 of UTF-8 JSON using the profile defined by `repairctl.py`.
The v0 schema has exactly five ASCII fields. This intentionally small profile
avoids language-dependent Unicode and floating point encodings until the format
has cross-language test vectors. Report names are developer-chosen slugs, not
globally verified product IDs.

## Limits

The bootstrap operator is a central dependency for issuer enrollment only.
Ledger storage has a lifetime; production operations need a restoration/renewal
policy and independently replayable archival projections. Clients should show
unknown rather than treating an unavailable entry as a positive result.
