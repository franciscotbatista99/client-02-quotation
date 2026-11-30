"""CLI checks (S8): the CLI lives in quotation/cli.py, pricing.py needs no `sys`, behaviour is unchanged.

Version-neutral: the CLI must return exactly what calculate_quote returns with its default rule version,
so these tests pass before (HP-V1 code) and after the CR-02 run (HP-V2 code).
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

from quotation.cli import main
from quotation.pricing import calculate_quote

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [{"sku": "HP-BOX", "quantity": 50}, {"sku": "HP-TAPE", "quantity": 10}]


def test_pricing_module_imports_no_sys_or_json():
    tree = ast.parse((ROOT / "quotation" / "pricing.py").read_text(encoding="utf-8"))
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert not imported & {"sys", "json"}, "CLI handling belongs in quotation/cli.py"


def test_cli_prints_the_default_quote(capsys):
    assert main([json.dumps({"items": ITEMS})]) == 0
    assert json.loads(capsys.readouterr().out) == calculate_quote(ITEMS)


def test_cli_accepts_a_plain_item_list(capsys):
    assert main([json.dumps(ITEMS)]) == 0
    assert json.loads(capsys.readouterr().out) == calculate_quote(ITEMS)


def test_cli_rejects_invalid_input(capsys):
    assert main([json.dumps({"items": [{"sku": "HP-BOX", "quantity": 0}]})]) == 2
    assert capsys.readouterr().err.startswith("Fehler: ")
    assert main(["not json"]) == 2
    assert main([]) == 2


def test_python_m_quotation_pricing_still_works():
    proc = subprocess.run([sys.executable, "-m", "quotation.pricing", json.dumps({"items": ITEMS})],
                          cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == calculate_quote(ITEMS)
