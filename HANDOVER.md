# Handover Document

**Version:** `HP-V2` | **Date:** `30-11-2026`  
**Prepared By:** `Team 2` | **Client:** `HansePack Handelsgesellschaft`  

## True Technical & Customer Status
* **Overall Status:** `Technically released: CR-02 run 85e3d10e, gate approved by Daniil, 201 tests passed, fresh checkout OK.`
* **Technical Readiness:** `Released as tag HP-V2 (5c74278); 201 product tests passed; no known calculation defects`
* **Customer acceptance:** `Pending – demonstrated in the customer demo on 30.11.2026, no formal acceptance recorded yet`

## Versioned Release (`HP-V2`)
Updated calculation from HP-V1 to HP-V2 as described below (source: session-06-08/Client_Brief_HansePack_en.md)
"Change shipping terms: below EUR 400.00 goods net after discount, charge EUR 15.00 shipping; from exactly EUR 400.00 shipping is free. Everything else remains unchanged."

## Rule versions
| Tag | Commit | Shipping (goods net after discount) |
|---|---|---|
| `HP-V1` | `3ef8387` | 1200 cent below 50000 cent, free from 50000 cent |
| **`HP-V2`** (release) | `5c74278` | **1500 cent below 40000 cent, free from exactly 40000 cent** |

Lines, discounts, rounding, validation (E01–E10) and JSON format are unchanged. Example: HP-BOX 50 + HP-TAPE 10 → total 173.75 EUR.

## Start

```bash
git clone https://github.com/franciscotbatista99/client-02-quotation.git
cd client-02-quotation
git checkout HP-V2
python3 -m quotation.web
```
Open http://localhost:8000 in a browser.

## Product Tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest
python -m pytest tests -q
```

## Known defects and limitations

No known calculation defects (201 product tests, HP-AC08 43 passed).


- The code runs only the delivered rule version **HP-V2** (any other value is rejected with an error). HP-V1 stays available in Git via tag `HP-V1` (`3ef8387`).
- The command line lives in `quotation/cli.py`; `python -m quotation.pricing '<json>'` still works.
- Course project: net amounts only, not a binding quotation; no authentication, local use only (`http.server`).