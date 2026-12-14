# v1.1.0 - the cold-read hardening release

Target commit: the public main that the signed `v1.1.0` tag points at. This
file ships inside that very commit, so the tag - not a hand-typed sha that
could drift - is the pointer of record; `git rev-parse v1.1.0^{commit}` prints it.

This release captures the full cold-read remediation arc (rounds R1-R12b): three
independent zero-context readers plus role-played second-line reviewers read the
live site, every verified finding was fixed at the source, and each fixed class
now has a machine gate so it stays fixed.

## What changed since v1.0.0

- **Executive voice site-wide** - plain decision-English first, spec detail in
  small print; insider jargon retired from every shipped page.
- **Readability floor** - no rendered text below 13px anywhere; the ink ladder
  and type scale normalized in both token homes. The interaction ledger now
  measures the minimum computed font size live on every page (all exactly 13px)
  and records it in `qa/interaction_matrix.json`.
- **Punctuation hygiene** - em dashes retired across the pages AND the whole
  non-archive source tree, in all four encodings they hide in (literal, escape,
  HTML entity, spaced en dash). Frozen archive copies keep their original bytes.
- **Two new trust-board-executed gates** - `scripts/emdash_gate.py` (179 checks)
  and `scripts/fontfloor_gate.py` (136 checks, four declaration forms including
  the css font shorthand that plain greps miss). The defect-class ledger grew to
  21 recorded classes, 19 machine-gated.
- **A pytest verify path** - `python3 -m pytest tests/ -v` from a fresh clone
  wraps every offline gate (expected from a fresh public clone: 7 passed,
  2 skipped, each skip naming its reason). See "Verify it yourself" in the
  README.

Headline figures are unchanged and still render from the sealed projection:
P50 $31.4M / P95 $99.4M / P99 $158.1M residual against $246.3M inherent.

## Note on v1.0.0

The public history is a clean-history snapshot: each release replaces the whole
tree, so older tags stay pinned to the tree they shipped with. `v1.0.0` points
at the July 2026 snapshot (`cf5fb24c`, owner-signed) and is superseded by this
release; it remains in place for provenance.
