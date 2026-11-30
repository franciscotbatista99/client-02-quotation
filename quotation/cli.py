"""Command line interface for the HansePack quotation (human-written, not changed by the Factory).

Usage: python -m quotation.pricing '{"items": [{"sku": "HP-BOX", "quantity": 50}]}'
   or: python -m quotation.cli '[{"sku": "HP-BOX", "quantity": 50}]'

Moved out of quotation/pricing.py in S8 so that the pricing module needs no `sys` import (the Factory
implementer blocks `sys`). Without an explicit "rule_version" the CLI uses the default of calculate_quote,
i.e. the currently delivered rule version.
"""

from __future__ import annotations

import json
import sys

from quotation.pricing import QuoteError, calculate_quote


def main(argv: list[str] | None = None) -> int:
    """Print the JSON quotation to stdout, or an error to stderr (exit code 2)."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Fehler: Exactly one JSON argument expected.", file=sys.stderr)
        return 2

    try:
        payload = json.loads(args[0])
        if isinstance(payload, dict) and "items" in payload:
            items = payload["items"]
            options = {"rule_version": payload["rule_version"]} if "rule_version" in payload else {}
        else:
            items = payload
            options = {}
        result = calculate_quote(items, **options)
    except (json.JSONDecodeError, QuoteError, TypeError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
