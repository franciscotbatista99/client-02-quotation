"""Product checks against the customer's reference values (Session 6, 7 and 8).

Expected values come ONLY from the unchanged customer file fixtures/HansePack_Referenzfaelle.json
(sha256 in fixtures/SHA256SUMS) – never from the generating agent. If a check fails, investigate
rule and implementation first; expected values are never adjusted silently.

S6: HP-AC01 (independence), HP-AC02 (Q01, Q03), first part of HP-AC04 (E01).
S7: HP-AC03 (all Q01–Q14, line values + totals), HP-AC04 (all E01–E10) – under HP-V1 (results kept in Git: Q-BASE).
S8: CR-02 / HP-V2 – shipping 1 500 cent below 40 000 cent goods net after discount, free from 40 000 cent.
    All checks now use the HP-V2 expectations; lines, discounts, rounding and validation stay identical to HP-V1
    (HP-AC08). Old HP-V1 shipping values are NOT treated as V2 regressions.

Run:  python -m pytest tests -q
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from quotation.pricing import QuoteError, calculate_quote

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"
REFERENCE = json.loads((FIXTURES / "HansePack_Referenzfaelle.json").read_text(encoding="utf-8"))
VALID = {case["id"]: case for case in REFERENCE["valid_cases"]}
INVALID = {case["id"]: case for case in REFERENCE["invalid_cases"]}
RULE_VERSION = "HP-V2"            # S8: CR-02
PREVIOUS_RULE_VERSION = "HP-V1"   # only to prove that lines/discounts did not change

TODAY_VALID = ["Q01", "Q03"]           # HP-AC02 (S6 scope, kept as regression)
ALL_VALID = sorted(VALID)               # HP-AC03: Q01–Q14
ALL_INVALID = sorted(INVALID)           # HP-AC04: E01–E10
LINE_FIELDS = ("sku", "quantity", "unit_price_cents", "list_amount_cents",
               "discount_percent", "discount_cents", "net_cents")
TOTAL_FIELDS = ("currency", "rule_version", "goods_net_cents", "shipping_cents", "total_cents")


# --------------------------------------------------------------------------- #
# HP-AC01 – independent product, unchanged customer fixtures
# --------------------------------------------------------------------------- #
def test_hp_ac01_fixtures_unchanged():
    for line in (FIXTURES / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split()
        actual = hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest()
        assert actual == digest, f"customer fixture {name} was modified"


def test_hp_ac01_pricing_has_no_factory_or_llm_dependency():
    source = (ROOT / "quotation" / "pricing.py").read_text(encoding="utf-8")
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    forbidden = {"src", "langchain", "langchain_core", "langchain_ollama", "langgraph", "ollama",
                 "openai", "requests", "httpx", "urllib", "socket"}
    assert not imported & forbidden, f"product logic must run without Factory/LLM/network: {imported & forbidden}"


def test_hp_ac01_pricing_does_not_read_expected_results():
    source = (ROOT / "quotation" / "pricing.py").read_text(encoding="utf-8")
    for marker in ("Referenzfaelle", "valid_cases", "expected_lines", "Q01", "Q03"):
        assert marker not in source, f"product logic must calculate, not look up reference results ({marker!r})"


# --------------------------------------------------------------------------- #
# HP-AC02 – Q01 and Q03 fully correct (lines + totals), now under HP-V2
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("case_id", TODAY_VALID)
def test_hp_ac02_lines_match_customer_values(case_id):
    case = VALID[case_id]
    quote = calculate_quote(case["input"]["items"], rule_version=RULE_VERSION)
    lines = [{field: line[field] for field in LINE_FIELDS} for line in quote["lines"]]
    assert lines == case["expected_lines"]


@pytest.mark.parametrize("case_id", TODAY_VALID)
def test_hp_ac02_totals_match_customer_values(case_id):
    case = VALID[case_id]
    quote = calculate_quote(case["input"]["items"], rule_version=RULE_VERSION)
    assert {field: quote[field] for field in TOTAL_FIELDS} == case["expected"][RULE_VERSION]


@pytest.mark.parametrize("case_id", TODAY_VALID)
def test_hp_ac02_money_values_are_integer_cents(case_id):
    quote = calculate_quote(VALID[case_id]["input"]["items"], rule_version=RULE_VERSION)
    values = [quote["goods_net_cents"], quote["shipping_cents"], quote["total_cents"]]
    for line in quote["lines"]:
        values += [line["unit_price_cents"], line["list_amount_cents"], line["discount_cents"], line["net_cents"]]
    assert all(type(v) is int for v in values), "money values must be integer cents (no float)"


def test_hp_ac02_is_deterministic():
    items = VALID["Q03"]["input"]["items"]
    assert calculate_quote(items) == calculate_quote(items)


# --------------------------------------------------------------------------- #
# HP-AC03 – all Q01–Q14 fully correct under HP-V2 (tiers, ROUND_HALF_UP, new shipping threshold)
# --------------------------------------------------------------------------- #
def test_hp_ac03_reference_file_has_all_cases():
    assert ALL_VALID == [f"Q{i:02d}" for i in range(1, 15)]
    assert ALL_INVALID == [f"E{i:02d}" for i in range(1, 11)]


@pytest.mark.parametrize("case_id", ALL_VALID)
def test_hp_ac03_lines_match_customer_values(case_id):
    case = VALID[case_id]
    quote = calculate_quote(case["input"]["items"], rule_version=RULE_VERSION)
    lines = [{field: line[field] for field in LINE_FIELDS} for line in quote["lines"]]
    assert lines == case["expected_lines"]


@pytest.mark.parametrize("case_id", ALL_VALID)
def test_hp_ac03_totals_match_customer_values(case_id):
    case = VALID[case_id]
    quote = calculate_quote(case["input"]["items"], rule_version=RULE_VERSION)
    assert {field: quote[field] for field in TOTAL_FIELDS} == case["expected"][RULE_VERSION]


@pytest.mark.parametrize("case_id", ALL_VALID)
def test_hp_ac03_totals_are_consistent_with_lines(case_id):
    quote = calculate_quote(VALID[case_id]["input"]["items"], rule_version=RULE_VERSION)
    assert quote["goods_net_cents"] == sum(line["net_cents"] for line in quote["lines"])
    assert quote["total_cents"] == quote["goods_net_cents"] + quote["shipping_cents"]
    for line in quote["lines"]:
        assert line["list_amount_cents"] == line["quantity"] * line["unit_price_cents"]
        assert line["net_cents"] == line["list_amount_cents"] - line["discount_cents"]


@pytest.mark.parametrize("case_id", ALL_VALID)
def test_hp_ac03_money_values_are_integer_cents(case_id):
    quote = calculate_quote(VALID[case_id]["input"]["items"], rule_version=RULE_VERSION)
    values = [quote["goods_net_cents"], quote["shipping_cents"], quote["total_cents"]]
    for line in quote["lines"]:
        values += [line["unit_price_cents"], line["list_amount_cents"], line["discount_cents"], line["net_cents"]]
    assert all(type(v) is int for v in values), "money values must be integer cents (no float, no bool)"


# --------------------------------------------------------------------------- #
# HP-AC04 – all invalid inputs E01–E10 are rejected in the Python business logic
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("case_id", ALL_INVALID)
def test_hp_ac04_invalid_input_is_rejected(case_id):
    with pytest.raises(QuoteError) as excinfo:
        calculate_quote(INVALID[case_id]["input"]["items"], rule_version=RULE_VERSION)
    assert str(excinfo.value).strip(), "error message must be understandable (not empty)"


@pytest.mark.parametrize("case_id", ALL_INVALID)
def test_hp_ac04_invalid_input_does_not_mutate_items(case_id):
    items = json.loads(json.dumps(INVALID[case_id]["input"]["items"]))
    with pytest.raises(QuoteError):
        calculate_quote(items)
    assert items == INVALID[case_id]["input"]["items"], "no silent conversion of invalid input"


def test_hp_ac04_duplicate_sku_is_not_aggregated():
    """E06: two lines with the same SKU must be rejected, not silently merged into one line."""
    with pytest.raises(QuoteError):
        calculate_quote(INVALID["E06"]["input"]["items"], rule_version=RULE_VERSION)


@pytest.mark.parametrize("case_id", ["E03", "E08", "E09"])
def test_hp_ac04_no_silent_type_coercion(case_id):
    """E03 1.5, E08 "50", E09 True: no int()/round() coercion into a seemingly valid quote."""
    with pytest.raises(QuoteError):
        calculate_quote(INVALID[case_id]["input"]["items"], rule_version=RULE_VERSION)


def test_hp_ac04_unknown_rule_version_is_rejected():
    with pytest.raises(QuoteError):
        calculate_quote(VALID["Q01"]["input"]["items"], rule_version="HP-V9")


# --------------------------------------------------------------------------- #
# HP-AC08 – change CR-02 (HP-V2): only shipping, total and rule version change
# --------------------------------------------------------------------------- #
V2_SHIPPING_CENTS = 1500
V2_FREE_FROM_CENTS = 40000


def test_hp_ac08_default_rule_version_is_hp_v2():
    """UI, CLI and export call calculate_quote without a version -> the delivered rule is HP-V2."""
    quote = calculate_quote(VALID["Q01"]["input"]["items"])
    assert quote["rule_version"] == "HP-V2"
    assert quote["shipping_cents"] == V2_SHIPPING_CENTS


@pytest.mark.parametrize("case_id", ALL_VALID)
def test_hp_ac08_lines_and_discounts_unchanged_from_hp_v1(case_id):
    """CR-02 must not change any line value: the customer's line expectations are the same for V1 and V2."""
    case = VALID[case_id]
    quote = calculate_quote(case["input"]["items"], rule_version=RULE_VERSION)
    lines = [{field: line[field] for field in LINE_FIELDS} for line in quote["lines"]]
    assert lines == case["expected_lines"]
    assert quote["goods_net_cents"] == case["expected"][PREVIOUS_RULE_VERSION]["goods_net_cents"]


@pytest.mark.parametrize("case_id", ALL_VALID)
def test_hp_ac08_only_shipping_total_and_version_differ_from_hp_v1(case_id):
    v1, v2 = VALID[case_id]["expected"][PREVIOUS_RULE_VERSION], VALID[case_id]["expected"][RULE_VERSION]
    changed = {key for key in v1 if v1[key] != v2[key]}
    assert changed <= {"shipping_cents", "total_cents", "rule_version"}
    quote = calculate_quote(VALID[case_id]["input"]["items"], rule_version=RULE_VERSION)
    assert quote["shipping_cents"] == (0 if quote["goods_net_cents"] >= V2_FREE_FROM_CENTS else V2_SHIPPING_CENTS)
    assert quote["total_cents"] == quote["goods_net_cents"] + quote["shipping_cents"]


def test_hp_ac08_q06_threshold_is_checked_after_discount():
    """Q06: HP-BOX x 200 -> list 50 000, 10 % discount 5 000 -> goods 45 000 >= 40 000 -> shipping free (V1: 1 200,
    because 45 000 < 50 000 after discount). Under V2 Q06 would also be free on the list amount, so the
    after-discount rule is additionally pinned by Q09 below."""
    quote = calculate_quote(VALID["Q06"]["input"]["items"], rule_version=RULE_VERSION)
    line = quote["lines"][0]
    assert (line["list_amount_cents"], line["discount_percent"], line["discount_cents"]) == (50000, 10, 5000)
    assert quote["goods_net_cents"] == 45000
    assert (quote["shipping_cents"], quote["total_cents"]) == (0, 45000)


def test_hp_ac08_q09_list_at_threshold_but_goods_below_pays_shipping():
    """Q09: HP-TAPE x 100 -> list exactly 40 000, 10 % discount 4 000 -> goods 36 000 < 40 000 -> shipping 1 500,
    total 37 500. This is the customer case that fails if the threshold were checked on the list amount."""
    quote = calculate_quote(VALID["Q09"]["input"]["items"], rule_version=RULE_VERSION)
    line = quote["lines"][0]
    assert (line["list_amount_cents"], line["discount_cents"], quote["goods_net_cents"]) == (40000, 4000, 36000)
    assert (quote["shipping_cents"], quote["total_cents"]) == (1500, 37500)


def test_hp_ac08_q10_exactly_at_new_threshold_is_free():
    """Q10: HP-FILM x 32 -> goods exactly 40 000 -> 'ab einschliesslich 400,00 EUR' -> shipping 0 (V1: 1 200)."""
    quote = calculate_quote(VALID["Q10"]["input"]["items"], rule_version=RULE_VERSION)
    assert quote["goods_net_cents"] == 40000
    assert (quote["shipping_cents"], quote["total_cents"]) == (0, 40000)


def test_hp_ac08_q11_just_below_new_threshold_pays_shipping():
    """Q11: HP-FILM x 31 -> goods 38 750 < 40 000 -> shipping 1 500 -> total 40 250 (V1: 1 200 / 39 950)."""
    quote = calculate_quote(VALID["Q11"]["input"]["items"], rule_version=RULE_VERSION)
    assert quote["goods_net_cents"] == 38750
    assert (quote["shipping_cents"], quote["total_cents"]) == (1500, 40250)


@pytest.mark.parametrize("case_id", ALL_INVALID)
def test_hp_ac08_validation_unchanged_under_hp_v2(case_id):
    with pytest.raises(QuoteError):
        calculate_quote(INVALID[case_id]["input"]["items"], rule_version=RULE_VERSION)
