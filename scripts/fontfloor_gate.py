#!/usr/bin/env python3
"""fontfloor_gate - no text below the 13px floor, in pages or in source.

The R10 ink round set a 13px floor for rendered text. R12 found the floor
had been applied to BUILT pages while the sources that rebuild them kept
the old sizes (atg/hv component css, domain js, the read-page stub
generators, the nav injector's font shorthand), so any rebuild would
silently regress. This gate enforces the floor at the artifact AND at the
source, the same two-sided posture as emdash_gate.

What it matches (value below 13 in any of these forms):
  - font-size: Npx            (css and inline styles)
  - font: ... Npx ...         (the css shorthand - the R12 rail bug's form)
  - fontSize: 'Npx'           (js style objects and assignments)
  - font-size="N"             (svg attribute, unitless or px)

Relative units (em/rem) are out of scope here; the interaction ledger
measures the minimum COMPUTED font size of every visible element live
per page and records it in qa/interaction_matrix.json, which covers them.

Exempt by design (same list as emdash_gate): docs/archive/ and root
archive/ frozen copies; hashed chain logs (*_log.jsonl); this gate itself.

Run from repo root:  python3 scripts/fontfloor_gate.py
Exit 0 = clean; exit 1 lists every violating context.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PAGES = [
    "PORTFOLIO_INDEX.html",
    "TOUR.html",
    "apps/risk-as-code-agent/docs/index.html",
    "apps/risk-as-code-agent/docs/journey.html",
    "apps/risk-as-code-agent/docs/board.html",
    "apps/risk-as-code-agent/docs/validation.html",
    "apps/risk-as-code-agent/docs/read.html",
    "apps/agent-trace-gov/docs/index.html",
    "apps/agent-trace-gov/docs/read.html",
    "apps/hypervelocity-risk-sim/docs/index.html",
    "apps/hypervelocity-risk-sim/docs/read.html",
]

FLOOR = 13.0

PATTERNS = [
    ("font-size-px", re.compile(r"font-size:\s*(\d+(?:\.\d+)?)px", re.IGNORECASE)),
    ("font-shorthand", re.compile(r"font\s*:\s*[^;}\"'\n]*?(\d+(?:\.\d+)?)px", re.IGNORECASE)),
    ("js-fontSize", re.compile(r"fontSize\s*[:=]\s*[\"']?(\d+(?:\.\d+)?)px", re.IGNORECASE)),
    ("svg-attr", re.compile(r"font-size=[\"'](\d+(?:\.\d+)?)(?:px)?[\"']", re.IGNORECASE)),
]

SUFFIXES = {".css", ".js", ".html", ".py", ".json", ".svg"}

# tree-scan exemptions: frozen archives, hashed chain logs, this gate itself
EXEMPT = re.compile(r"(^|/)archive/|_log\.jsonl$|^scripts/fontfloor_gate\.py$")


def _violations(s: str):
    out = []
    for name, pat in PATTERNS:
        for m in pat.finditer(s):
            if float(m.group(1)) < FLOOR:
                out.append((name, m.start(), m.group(0)))
    return out


def _report(rel: str, s: str, hits, prefix: str = "") -> None:
    print(f"  FAIL  {prefix}{rel}: {len(hits)} below-floor size(s)")
    for name, i, frag in hits[:5]:
        print(f"          [{name}] …{s[max(0, i - 40):i + 50].strip()!r}…")


def _tree_files():
    """Tracked files via git when available, else a filtered walk."""
    import subprocess
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.split()
        return [f for f in out
                if Path(f).suffix in SUFFIXES and not EXEMPT.search(f)]
    except Exception:
        files = []
        for p in ROOT.rglob("*"):
            if not p.is_file() or p.suffix not in SUFFIXES:
                continue
            rel = p.relative_to(ROOT).as_posix()
            if rel.startswith((".git/", "PORTFOLIO_REVIEW/", "landing/")) or EXEMPT.search(rel):
                continue
            files.append(rel)
        return files


def main() -> int:
    bad = 0
    for rel in PAGES:
        s = (ROOT / rel).read_text(encoding="utf-8")
        hits = _violations(s)
        if not hits:
            print(f"  OK    {rel}")
            continue
        bad += len(hits)
        _report(rel, s, hits)

    tree_files = 0
    tree_bad = 0
    for rel in _tree_files():
        try:
            s = (ROOT / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary or unreadable
        tree_files += 1
        hits = _violations(s)
        if hits:
            tree_bad += len(hits)
            bad += len(hits)
            _report(rel, s, hits, prefix="tree: ")
    print(f"  tree  {tree_files} non-archive style-bearing files scanned · {tree_bad} violation(s)")

    if bad:
        print(f"fontfloor_gate: {bad} violation(s) - fix at the SOURCE and rebuild.")
        return 1
    print(f"fontfloor_gate: Summary: {len(PAGES) + tree_files} PASS · 0 FAIL · {len(PAGES) + tree_files} total "
          f"(pages {len(PAGES)} + tree {tree_files}; floor {FLOOR:g}px; archives and hashed chain "
          f"logs exempt by design)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
