# Handover Document

**Version:** `HP-V2` | **Date:** `30-11-2026`  
**Prepared By:** `Team 2` | **Client:** `HansePack Handelsgesellschaft`  

## True Technical & Customer Status
* **Overall Status:** `Technically released: CR-02 run 85e3d10e, gate approved by Daniil, 201 tests passed, fresh checkout OK.`
* **Technical Readiness:** `Stable - no bugs`
* **Customer / UAT Readiness:** `Ready to be used`

## Versioned Release (`HP-V2`)
Updated calculation from HP-V1 to HPV2 as described below (source: session-06-08/Client_Brief_HansePack_en.md)
"Change shipping terms: below EUR 400.00 goods net after discount, charge EUR 15.00 shipping; from exactly EUR 400.00 shipping is free. Everything else remains unchanged."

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

## Known Defects

At 375px there is horizontal overflow as responsive design has not fully been implemented.