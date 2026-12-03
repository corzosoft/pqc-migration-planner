# PQC Migration Planner

Turn a cryptographic inventory into a prioritized CSV backlog and a Markdown briefing for decision makers. Each asset gets a rationale, an owner or an explicit ownership gap, a next action and any follow-up work. The CLI runs locally using the Python standard library. [Guide en français](README.fr.md) · [Guía en español](README.es.md).

## Try it

Use Python 3.10 or newer in a virtual environment. From a clone of this repository:

```sh
python -m pip install .
pqc-plan --inventory examples/standalone-inventory.csv --context examples/context.csv --out-dir output/first-plan
```

Open [the example briefing](examples/plan/briefing.md) and [full backlog](examples/plan/backlog.csv). All examples are fictional. A settlement gateway with a ten-year confidentiality horizon is P1. Its owner must obtain evidence of the negotiated key exchange, escalate an unanswered vendor request and agree a test window. An archive with missing ownership gets an assignment task.

The CLI publishes the reports together. Repeating an identical run succeeds. For a changed plan, use a new output directory so you can compare decisions over time.

## Use an existing inventory

Use the output CSV of [PQC Inventory Kit](https://github.com/corzosoft/pqc-inventory-kit), or copy the [standalone template](examples/standalone-inventory.csv). Additional inventory columns are accepted. The required headers are:

```csv
schema_version,asset_id,service,owner,vendor,key_exchange,key_exchange_evidence,observed_on
```

Use schema version `1`, one unique identifier per asset, and a service name. Supply the key exchange, its evidence reference and ISO observation date together, or leave all three blank. A certificate signature alone cannot establish which key exchange was negotiated.

Join the inventory to [a business context CSV](examples/context.csv) by `asset_id`:

| Field | Accepted values |
| --- | --- |
| `criticality` | `high`, `medium`, `low` or `unknown` |
| `confidentiality_years` | Whole nonnegative years or `unknown` |
| `vendor_status` | `ready`, `planned`, `unresponsive`, `internal` or `unknown` |
| `change_window` | Planned date as `YYYY-MM-DD` or `unknown` |

Blank values mean unknown. Assets without a context row stay in the plan. Duplicate IDs, invalid values, unsupported schema versions and context rows without a matching inventory asset produce a validation error.

## How priorities work

The following first-match rules order discovery and pilot work. They are planning assumptions that a service owner can review.

| Priority | Rule |
| --- | --- |
| P1 | High business criticality, or confidentiality period at or above the planning threshold. |
| P2 | Otherwise, medium or unknown criticality, unknown confidentiality period, or an unresponsive vendor. |
| P3 | Remaining low-criticality assets below the threshold. |

The default threshold is ten years. Override it with `--long-lived-years 7` to reflect your policy. It is a planning parameter rather than a predicted quantum-computing deadline. Within each priority, results sort by asset ID. Actions first identify an owner, clarify missing business context, establish key-exchange evidence, resolve vendor questions and agree a window, then validate a pilot. The planner accepts a supplier’s declared status as input; a pilot still needs compatibility, performance and rollback evidence.

Before sharing a briefing, review free-form business fields and evidence references for sensitive information. Import CSV columns as text when using spreadsheet software.

## Development and references

Run `python -m unittest discover -s tests -v` after installation. Code and examples use the MIT license.

- [Joint CISA, NSA and NIST guidance on inventories, vendors and migration planning](https://www.nccoe.nist.gov/sites/default/files/2023-08/quantum-readiness-fact-sheet.pdf)
- [Canadian Centre for Cyber Security migration roadmap and its federal scope](https://www.cyber.gc.ca/en/guidance/roadmap-migration-post-quantum-cryptography-government-canada-itsm40001)
