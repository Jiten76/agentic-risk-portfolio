#!/usr/bin/env python3
"""inject_index_snapshot - server-render the landing hero from the seal (S7).

PORTFOLIO_INDEX.html hydrates its hero numerals ($99.4M residual P95, agent
findings, the detection gap) from the dashboards' own sealed projections via
`fetch()`. The 2026-12-09 credibility audit (S7) caught two failure modes:

  1. On a `file://` open or any failed fetch the tiles fell back to a
     `#strip-snapshot` element that **did not exist** in the repo file (it was
     only injected into the review-bundle copy), so the hero painted the
     literal "open →".
  2. With JS off, or for the first frame, the numerals were the placeholder
     "…" - a reader/scraper/screenshot could carry that away as the headline.

This script fixes both at the SOURCE, from the seal, never by hand:
  • it writes the true numerals straight into the initial DOM (so a no-JS or
    pre-fetch reader sees the real number - the count-up only animates them in);
  • it inlines a `#strip-snapshot` JSON block carrying the same sealed leaves,
    so a failed fetch degrades to the real value instead of "open →".

The values are derived from the sealed projections the landing already reads -
identical to what the live `fetch()` path renders - so server-rendered DOM and
hydrated DOM agree. `scripts/number_gate.py` re-verifies them against the seal.

Idempotent: re-run it after the seal changes and it rewrites the numerals.

Usage:  python3 scripts/inject_index_snapshot.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "PORTFOLIO_INDEX.html"
RAC = ROOT / "apps/risk-as-code-agent/outputs/v2_0a/2026-Q3_projection.json"
ATG = ROOT / "apps/agent-trace-gov/outputs/2026-06_atg_projection.json"
HV = ROOT / "apps/hypervelocity-risk-sim/docs/projection.json"


def _m(x: float) -> str:
    return f"${x / 1e6:.1f}M"


def values() -> dict:
    rac = json.loads(RAC.read_text())
    atg = json.loads(ATG.read_text())
    hv = json.loads(HV.read_text())
    pt = rac["exposure"]["portfolio_total"]
    npat = len(rac["inherent_residual"]["by_pattern"])
    inc = (rac.get("journey_spine") or {}).get("incident") or {}
    step = (inc.get("narrative_steps") or [{}])[0]
    reg = hv["domains"]["deployment_cascade"]["comparison"]["regimes"]
    man = reg["traditional"]["metrics"]["detection_time_min"]["value"]
    ins = reg["risk_as_code"]["metrics"]["detection_time_min"]["value"]
    atg_total = atg["meta"]["counts"]["findings_total"]
    peak = step.get("derived_peak")
    return {
        # initial-DOM text (exactly what the hydration JS would paint)
        "door-rac": _m(pt["p95_usd"]),
        "rac-inh": f" against {_m(pt['inherent_p95_usd'])} before controls",
        "rac-npat": f"The engine prices {npat} failure patterns. ",
        "door-atg": f"{atg_total} findings",
        "door-hv": f"{man} → {ins} min",
        "inc-stamp": f"{inc.get('date','')} · {inc.get('id','SEEDED INCIDENT')}",
        "inc-peak": (f"{round(peak):,} msgs" if peak else "-"),
        "inc-ratio": (f" - {step['derived_peak_over_baseline']}× its baseline"
                      if step.get("derived_peak_over_baseline") else ""),
        # #strip-snapshot - the failed-fetch fallback the strip consumes
        "snapshot": {
            "built_from": rac.get("meta", {}).get("generated_at", ""),
            "rac_p95": pt.get("p95_usd"),
            "atg_total": atg_total,
            "hv": {"man": man, "ins": ins},
        },
    }


def _set_slot(html: str, slot: str, tag: str, text: str) -> str:
    """Replace the inner text of the element carrying data-slot="<slot>"."""
    pat = re.compile(
        r'(<' + tag + r'\b[^>]*\bdata-slot="' + re.escape(slot) + r'"[^>]*>)(.*?)(</' + tag + r'>)',
        re.S)
    new, n = pat.subn(lambda m: m.group(1) + text + m.group(3), html, count=1)
    if n != 1:
        raise SystemExit(f"inject_index_snapshot: slot {slot!r} ({tag}) not found once (n={n})")
    return new


def main() -> int:
    v = values()
    html = INDEX.read_text()

    for slot, tag in [("door-rac", "a"), ("rac-inh", "small"), ("rac-npat", "span"),
                      ("door-atg", "div"), ("door-hv", "div"),
                      ("inc-stamp", "span"), ("inc-peak", "b"), ("inc-ratio", "span")]:
        html = _set_slot(html, slot, tag, v[slot])

    snap = ('<script id="strip-snapshot" type="application/json">'
            + json.dumps(v["snapshot"], separators=(",", ":")) + "</script>")
    # refresh an existing block, else inject before the hydration script
    if 'id="strip-snapshot"' in html:
        html = re.sub(r'<script id="strip-snapshot" type="application/json">.*?</script>',
                      lambda _m: snap, html, count=1, flags=re.S)
    else:
        marker = "<script>\n// Shared-object strip + door hydration"
        if marker not in html:
            raise SystemExit("inject_index_snapshot: hydration-script marker not found")
        html = html.replace(marker, snap + "\n" + marker, 1)

    INDEX.write_text(html)
    print("inject_index_snapshot: server-rendered hero from the seal -",
          f"{v['door-rac']} · {v['door-atg']} · {v['door-hv']}; #strip-snapshot inlined")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
