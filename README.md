# Repair Commons

An open protocol for sharing independently reproduced repair results. Start with
out-of-warranty laptops and desktop electronics. No token, payments, ownership
NFT, or customer registry.

A repair café in Kaduna documents why a model of laptop intermittently fails to
boot, and publishes an evidence package. A second shop tries the same procedure on
another unit and independently reports whether it worked. A library refurbishment
team checks those reports before buying replacement parts. They can also see a
negative report or a publisher withdrawal rather than trusting a screenshot or a
single platform's "verified" badge.

**Why Stellar?** Shops and archives can operate their own publishing and discovery
tools, while sharing a record of who committed to which evidence at which point,
including withdrawals. The contract cannot tell whether a physical repair worked
or whether two shops are truly independent. Local communities choose which issuers
they trust and clients display evidence and dissent, not a single truth score.
If one trusted operator owns all the writers and readers, use a database instead.

## Prototype
- `contracts/registry`: Soroban registry for reports, independent reproduction
  and refutation, and publisher withdrawal. Prototype maintainers enroll issuers.
- `repairctl.py`: strict off-chain envelope validation, canonicalization and
  SHA-256 commitment for the registry.
- `fixtures/`: fictional demonstration evidence, never repair instructions.
- `docs/`: protocol decisions, limits, and contributor workstreams.

Run the off-chain demo and tests:
```sh
python3 repairctl.py hash fixtures/report.json
python3 -m unittest discover -s tests -v
```

With Rust and the Stellar CLI installed:
```sh
cargo test --workspace
stellar contract build
```

This is an experimental prototype, not deployed, audited, a recall authority, or
a source of safety certification.

For an offline demonstration of linked evidence and a normalized registry export:

```sh
python3 -m repaircommons bundle fixtures/demo
python3 -m repaircommons replay fixtures/demo/events.jsonl
```

The export is fictional; the replay command does not fetch the Stellar ledger
or authenticate its source. Do not use the demo as evidence about real products.

Search a local catalog with explicit filters:
```sh
python3 -m repaircommons search fixtures/catalog --model demo-laptop-42 --revision rev-2
```

For scripts, place `--json-errors` before the subcommand to receive a stable
error object on stderr.
