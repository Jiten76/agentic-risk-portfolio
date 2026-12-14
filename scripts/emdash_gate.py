#!/usr/bin/env python3
"""emdash_gate - zero em-dashes everywhere (owner ruling, 2026-12-11, widened
same day to "all of it"; placeholder glyphs are NOT exempt - R11c).

The no-em-dash rule covers the RENDERED pages AND the whole non-archive
source tree: code and test comments, scripts, generators, data prose,
empty-value fallbacks. Enforced at the artifact AND at the source so a
regression cannot ship. There is no placeholder whitelist: a gate that
whitelists the thing it polices is not a gate.

Rules (same for pages and tree):
  - U+2014 (em dash) is banned everywhere, as a literal character AND as a
    backslash-u2014 escape sequence (escapes decode to em-dashes in the
    rendered DOM). Missing values render as a plain hyphen (owner choice,
    2026-12-11).
  - U+2013 (en dash) is banned when SPACED (" - ", a prose dash). Unspaced
    numeric ranges (e.g. 2026-Q3 era tokens) remain legal.

Exempt by design (the ONLY exemptions, owner-ratified): docs/archive/ and
root archive/ frozen copies; hashed chain logs whose bytes a seal records
(*_log.jsonl - they wait for a real re-seed); this gate's own regex
constants.

Run from repo root:  python3 scripts/emdash_gate.py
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

EM, EN = "—", "–"
ESC = re.compile(r"\\u2014")
# HTML-entity forms render as an em-dash too (caught post-R11c: &mdash; in the
# atg shell escaped both the literal and the escape scan)
ENTITY = re.compile(r"&mdash;|&#8212;|&#x2014;", re.IGNORECASE)

# tree-scan exemptions: frozen archives, hashed chain logs, this gate itself
EXEMPT = re.compile(r"(^|/)archive/|_log\.jsonl$|^scripts/emdash_gate\.py$")


def _violations(s: str):
    hits = [m.start() for m in re.finditer(EM, s)]
    esc_hits = [m.start() for m in ESC.finditer(s)] + [m.start() for m in ENTITY.finditer(s)]
    en_hits = [m.start() for m in re.finditer(" " + EN + " ", s)]
    return hits, esc_hits, en_hits


def _report(rel: str, s: str, hits, esc_hits, en_hits, prefix: str = "") -> None:
    print(f"  FAIL  {prefix}{rel}: {len(hits)} em-dash / {len(esc_hits)} escape/entity-encoded / "
          f"{len(en_hits)} spaced en-dash")
    for i in (hits + esc_hits + en_hits)[:5]:
        print(f"          …{s[max(0, i - 40):i + 40].strip()!r}…")


def _tree_files():
    """Tracked files via git when available, else a filtered walk."""
    import subprocess
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.split()
        return [f for f in out if not EXEMPT.search(f)]
    except Exception:
        files = []
        for p in ROOT.rglob("*"):
            if not p.is_file():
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
        hits, esc_hits, en_hits = _violations(s)
        if not hits and not esc_hits and not en_hits:
            print(f"  OK    {rel}")
            continue
        bad += len(hits) + len(esc_hits) + len(en_hits)
        _report(rel, s, hits, esc_hits, en_hits)

    tree_files = 0
    tree_bad = 0
    for rel in _tree_files():
        try:
            s = (ROOT / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary or unreadable: not prose
        tree_files += 1
        hits, esc_hits, en_hits = _violations(s)
        n = len(hits) + len(esc_hits) + len(en_hits)
        if n:
            tree_bad += n
            bad += n
            _report(rel, s, hits, esc_hits, en_hits, prefix="tree: ")
    print(f"  tree  {tree_files} non-archive source files scanned · {tree_bad} violation(s)")

    if bad:
        print(f"emdash_gate: {bad} violation(s) - fix at the SOURCE and rebuild.")
        return 1
    print(f"emdash_gate: Summary: {len(PAGES) + tree_files} PASS · 0 FAIL · {len(PAGES) + tree_files} total "
          f"(pages {len(PAGES)} + tree {tree_files}; NO placeholder whitelist; archives and hashed "
          f"chain logs exempt by design)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
