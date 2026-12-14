"""One pytest per offline gate, so `python3 -m pytest tests/` proves the tree.

Each test shells out to a gate that already exists and asserts its exit code
and summary line - the gates stay the single source of truth; nothing is
re-implemented here. Gates that need an app virtualenv (the spoke audits run
against pinned deps, and the atg audit imports langgraph by design) SKIP with
the missing dependency named, rather than failing on a machine that only has
the standard library.

Fresh-clone expectations (offline, repo root):
    python3 -m pytest tests/ -v
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RAC = ROOT / "apps" / "risk-as-code-agent"
ATG = ROOT / "apps" / "agent-trace-gov"
HV = ROOT / "apps" / "hypervelocity-risk-sim"


def _run(script: Path, cwd: Path, pythonpath: list[Path] | None = None):
    env = dict(os.environ)
    if pythonpath:
        env["PYTHONPATH"] = os.pathsep.join(str(p) for p in pythonpath)
    return subprocess.run([sys.executable, str(script)], cwd=cwd,
                          capture_output=True, text=True, env=env)


def _assert_gate(r, *expected: str):
    """Exit 0 and every expected fragment present; a missing third-party
    dependency is a documented SKIP, never a silent pass or an opaque fail."""
    if r.returncode != 0:
        m = re.search(r"ModuleNotFoundError: No module named '([^']+)'", r.stderr or "")
        if m:
            pytest.skip(f"optional dependency not installed: {m.group(1)} "
                        f"(this gate runs inside its app virtualenv; see README)")
        pytest.fail(f"gate exited {r.returncode}\n--- stdout tail ---\n"
                    f"{(r.stdout or '')[-1500:]}\n--- stderr tail ---\n{(r.stderr or '')[-1500:]}")
    for frag in expected:
        assert frag in r.stdout, f"expected {frag!r} in gate output; got tail:\n{r.stdout[-1500:]}"


def test_emdash_gate():
    r = _run(ROOT / "scripts" / "emdash_gate.py", ROOT)
    _assert_gate(r, "0 FAIL", "emdash_gate: Summary:")


def test_fontfloor_gate():
    r = _run(ROOT / "scripts" / "fontfloor_gate.py", ROOT)
    _assert_gate(r, "0 FAIL", "fontfloor_gate: Summary:")


def test_number_gate():
    r = _run(ROOT / "scripts" / "number_gate.py", ROOT)
    _assert_gate(r, "OK")


def test_gate_falsification_harness():
    r = _run(RAC / "tools" / "test_gate_falsification.py", RAC,
             pythonpath=[RAC, ROOT / "packages" / "ui-system"])
    _assert_gate(r, "7/7")


def test_rac_audit():
    r = _run(RAC / "tools" / "audit_v2_0a.py", RAC,
             pythonpath=[RAC, ROOT / "packages" / "ui-system"])
    _assert_gate(r, "0 FAIL", "Summary:")


def test_atg_audit():
    r = _run(ATG / "tools" / "audit_atg.py", ATG,
             pythonpath=[ATG, ROOT / "packages" / "ui-system"])
    _assert_gate(r, "0 FAIL", "Summary:")


def test_hv_audit():
    r = _run(HV / "tools" / "audit_hv.py", HV,
             pythonpath=[HV, ROOT / "packages" / "ui-system"])
    _assert_gate(r, "0 FAIL", "Summary:")


@pytest.mark.skipif(not (ROOT / "PORTFOLIO_REVIEW" / "verify_bundle.py").exists(),
                    reason="review bundle is a private working artifact - "
                           "not part of the public snapshot")
def test_verify_bundle():
    r = _run(ROOT / "PORTFOLIO_REVIEW" / "verify_bundle.py", ROOT)
    _assert_gate(r, "0 FAIL", "Summary:")


def test_readme_expected_lines_match_live_gates():
    """The README's "Verify it yourself" section quotes exact expected summary
    lines. Hand-typed numbers drift when the tree changes, so this test holds
    the README to the gates' live output - the same render-from-data rule the
    site itself follows."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for script, fragment_re in [
        ("emdash_gate.py", r"#\s*(Summary: .*total)"),
        ("fontfloor_gate.py", r"#\s*(Summary: .*total)"),
        ("number_gate.py", r"#\s*(OK - .*\.)"),
    ]:
        line = next((l for l in readme.splitlines()
                     if script in l and "#" in l), None)
        assert line, f"README verify section lost its {script} line"
        m = re.search(fragment_re, line)
        assert m, f"README {script} line carries no expected output: {line!r}"
        r = _run(ROOT / "scripts" / script, ROOT)
        assert r.returncode == 0
        assert m.group(1) in r.stdout, (f"README promises {m.group(1)!r} for {script} "
                                        f"but the gate now prints:\n{r.stdout[-400:]}")
