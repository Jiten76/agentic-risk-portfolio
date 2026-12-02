"""Headless render-fidelity check: the spine renders the audited data faithfully.

An INDEPENDENT second path to the browser conservation probe (C26, which compares
the spine to the human-reviewed frozen classic). This instead checks the spine
against its own data source, in pure Python — a different code path than the
JS/HTML renderer, so a renderer that drops, mis-rounds, or pulls the wrong field
is caught here rather than mirrored:

  A. data fidelity   — the projection embedded in the spine DOM
                       (<script id="projection-source">) is semantically equal to
                       the canonical projection the audits + OSCAL validate. The
                       page renders the SAME data it is audited against.
  B. render fidelity — the headline exposure figures, formatted here in Python
                       from the raw embedded values (mirroring the page's fmtUsd),
                       appear verbatim in the rendered page. A missing string means
                       the renderer did not faithfully emit that number.

Stdlib only (no bs4 / jsonschema / browser) — fits the repo's zero-extra-deps bar.
Run:  python3 tools/conservation_data_check.py            (gates; exit 1 on fail)
      python3 tools/conservation_data_check.py --self-test (proves non-vacuity)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # apps/risk-as-code-agent
INDEX = ROOT / "docs" / "index.html"
PROJ_DIR = ROOT / "outputs" / "v2_0a"


def embedded_projection(html: str) -> dict:
    m = re.search(r'<script[^>]*id="projection-source"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("no <script id='projection-source'> in the spine")
    return json.loads(m.group(1))


def canonical_projection() -> dict:
    globs = sorted(PROJ_DIR.glob("*_projection.json"))
    if not globs:
        raise FileNotFoundError(f"no projection under {PROJ_DIR}")
    return json.loads(globs[-1].read_text())


def fmt_usd(n: float) -> str:
    """Mirror the page's JS fmtUsd: '$' + (v/1e6).toFixed(1) + 'M' for >= $1M."""
    return f"${n / 1e6:.1f}M"


def headline_figures(proj: dict) -> dict[str, int]:
    pt = proj["exposure"]["portfolio_total"]
    return {"P50": int(pt["p50_usd"]), "P95": int(pt["p95_usd"])}


def run(index_html: str) -> list[tuple[str, bool, str]]:
    out: list[tuple[str, bool, str]] = []
    emb = embedded_projection(index_html)
    canon = canonical_projection()
    out.append((
        "A data fidelity — embedded projection == canonical (audited) projection",
        emb == canon,
        "equal" if emb == canon else "DIVERGENT: the page renders data the audits never saw",
    ))
    # render fidelity uses the page's OWN embedded data as the source of truth —
    # did the renderer faithfully emit it?
    for label, val in headline_figures(emb).items():
        s = fmt_usd(val)
        found = s in index_html
        out.append((
            f"B render fidelity — headline {label} ({val}) emitted verbatim as {s}",
            found,
            "present" if found else f"MISSING — renderer did not emit {s}",
        ))
    return out


def main() -> int:
    html = INDEX.read_text(encoding="utf-8")
    if "--self-test" in sys.argv:
        # Non-vacuity: simulate a renderer that mis-emits the P95 headline, and
        # assert the render-fidelity gate catches it (while data fidelity can't).
        figs = headline_figures(embedded_projection(html))
        mutated = html.replace(fmt_usd(figs["P95"]), "$1.2M")  # renderer bug
        res = run(mutated)
        b_p95_failed = any((not ok) and "P95" in label and label.startswith("B") for label, ok, _ in res)
        print(f"self-test (renderer mis-emits P95 → $1.2M): "
              f"{'CAUGHT — render-fidelity gate is non-vacuous' if b_p95_failed else 'VACUOUS — missed it'}")
        return 0 if b_p95_failed else 1
    res = run(html)
    for label, ok, detail in res:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label} · {detail}")
    return 0 if all(ok for _, ok, _ in res) else 1


if __name__ == "__main__":
    sys.exit(main())
