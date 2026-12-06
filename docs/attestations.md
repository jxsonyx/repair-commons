# Offline attestation envelope v0

The schema is `repair-commons/attestation-v0`. The report is a lowercase
nonzero SHA-256 digest. Method and observation are bounded ASCII slugs,
not arbitrary patient, customer, or workshop identifiers. The outcome
is reproduced, refuted, or inconclusive. Fields are exactly these five
keys including schema. Unknown fields and repeated keys are invalid.

Hash compact UTF-8 JSON with keys sorted lexically. An envelope may be
hashed without having the original report. A bundle verifier must also
check that it points to the supplied report. Passing the offline checks
proves those records agree byte-for-byte, not that an observation is true
or that a workshop is approved to publish it on chain.
