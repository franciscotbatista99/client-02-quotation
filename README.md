# client-02-quotation – HansePack quotation calculator

Quotation calculator for **HansePack Handelsgesellschaft**, a fictional B2B packaging supplier (HAW Hamburg course project, customer project 02, Sessions 6–8). Not a real offer: *Net amounts – course project, not a binding quotation.*

This is a separate product repository. It is developed through the team's existing Factory ([`cait33/agentic_ai`](https://github.com/cait33/agentic_ai), project configs `projects/quotation-02*.json`, S8 change request: `projects/quotation-02-t8.json`) but **runs and is tested without the Factory, an LLM, a network or a database**.

Previous customer (Nordwerk website) is a different product: [`client-01-website`](https://github.com/franciscotbatista99/client-01-website), frozen at tag `v1.0` (`f1575ad`).

## Status

| Session | Scope | State |
|---|---|---|
| S6 (16.11.) | Repo, customer fixtures, Python calculation for HP-BOX × 1 / × 50, reject quantity 0 (HP-AC01 initial, HP-AC02, HP-AC04 E01) | done |
| S7 (23.11.) | All Q01–Q14 and E01–E10, simple web UI, JSON export, fresh-checkout release candidate (tag `Q-BASE` / `HP-V1`) | done |
| S8 (30.11.) | Change request CR-02 (shipping rule HP-V2) through the Factory (run `85e3d10e`), regression, release tag `HP-V2` and handover (`HANDOVER.md`) | done |

Customer issue with scope, open questions and assumptions: issue #2. Change request CR-02 with impact analysis: issue #8.

## Releases and rule versions

| Tag | Commit | Rule version | Shipping rule (goods net after discount) |
|---|---|---|---|
| `HP-V1` (= `Q-BASE`) | `3ef8387` | HP-V1 | 1200 cent below 50000 cent, free from 50000 cent |
| **`HP-V2`** (current release) | `5c74278` | **HP-V2** | **1500 cent below 40000 cent, free from exactly 40000 cent** |

Lines, discount tiers, rounding (ROUND_HALF_UP), validation E01–E10 and the JSON format are identical in both versions;
only `shipping_cents`, `total_cents` and `rule_version` changed. The code runs only the delivered rule version
(HP-V2; any other value is rejected with an error). HP-V1 stays available in Git via tag `HP-V1`.

Use the release:

```bash
git clone https://github.com/franciscotbatista99/client-02-quotation.git
cd client-02-quotation
git checkout HP-V2
```

## Requirements

- Python 3.12
- No runtime dependencies – calculation, export and web UI use the standard library only
- `pytest` for the product checks

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Product tests

```bash
python -m pytest
```

| File | Checks |
|---|---|
| `tests/test_fixtures.py` | Customer fixtures byte-identical (sha256), catalogue = brief price table, Q01–Q14/E01–E10 present, product code does not read the expected answers |
| `tests/test_reference_cases.py` | Independence of `pricing.py` (HP-AC01), Q01/Q03 (HP-AC02), all Q01–Q14 line values + totals under HP-V2 (HP-AC03), all E01–E10 rejected in Python, no type coercion / SKU aggregation (HP-AC04), CR-02: lines/discounts unchanged vs. HP-V1, only shipping/total/rule version differ, Q06/Q09/Q10/Q11 explicit (HP-AC08) |
| `tests/test_export.py` | JSON export = calculation = customer values for Q01–Q14, integer cents, rule version (HP-AC06) |
| `tests/test_web.py` | Web UI: page with form, net notice and download; API returns the customer values; invalid E01–E10 come back as an error; displayed text = exported JSON (HP-AC05/06) |
| `tests/test_cli.py` | Command line: output = calculation with the delivered rule version, errors → exit code 2, `python -m quotation.pricing` works, `pricing.py` needs no `sys`/`json` |

Test names follow `test_hp_acNN_*` so the Factory can map results to the HansePack acceptance criteria.
Expected values come only from `fixtures/HansePack_Referenzfaelle.json` (`expected["HP-V1"]` / `expected["HP-V2"]`), never from the generating agent.
Result at release `HP-V2`: **201 passed**.

## Start

Web UI (local, no Factory, no LLM, no database):

```bash
python -m quotation.web            # then open http://127.0.0.1:8000
python -m quotation.web --port 8080
```

Enter 1–3 lines (article + quantity), click **Berechnen**, then **JSON herunterladen**. The page shows
"Nettobeträge – Lehrprojekt, kein verbindliches Angebot". Every input is checked in the Python business logic;
invalid input shows an error and no quotation. The table and the download come from the same JSON text.

Command line (same input format as the customer reference cases; implemented in `quotation/cli.py`):

```bash
python -m quotation.pricing '{"items": [{"sku": "HP-BOX", "quantity": 50}]}'
```

Example HP-V2: HP-BOX 50 + HP-TAPE 10 → shipping 1500, total 17375 cent (173.75 EUR).

## Structure

| Path | Content | Maintained by |
|---|---|---|
| `quotation/pricing.py` | Calculation + validation (HP-V2 since CR-02, Factory run `85e3d10e`) | Factory agent + human review |
| `quotation/cli.py` | Command line (moved out of `pricing.py` in S8, so the agent-written module needs no `sys`) | team (human-written) |
| `quotation/export.py` | JSON export `quote_to_json` | Factory agent (S7 task 1) + human review |
| `quotation/web.py` | Local web UI + `/api/quote` (stdlib `http.server`) | team (human-written) |
| `quotation/catalog.py` | Loads the binding catalogue | team (human-written) |
| `fixtures/` | Binding customer files, unchanged, with `SHA256SUMS` and [`SOURCE.md`](fixtures/SOURCE.md) | customer (read-only) |
| `tests/` | Product checks against the customer values | team (not the generating agent) |

## Rules for this repo

- Prices come only from `fixtures/HansePack_Katalog.json`; the expected results in `HansePack_Referenzfaelle.json` are used by tests only.
- Money as integer cents; discount per line, ROUND_HALF_UP to whole cents; no binary floating-point rounding; no price calculation by an LLM.
- Invalid input raises an understandable error in the Python business logic; no apparently valid quotation.
- Every change via pull request with green `python -m pytest` and a named human reviewer.