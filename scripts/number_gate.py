#!/usr/bin/env python3
"""number_gate - the prose-vs-seal drift gate (D4 / brand-killer B1).

The portfolio's thesis is "every number is re-checkable from the sealed
source." The one way that thesis defeats itself is a *hand-typed* headline
number in the Markdown that drifts from the sealed JSON the site renders
(the 2026-12-09 credibility audit, finding B1 - all four review lenses). A
reader checks the headline first, clicks through, and watches it change.

This gate closes that hole: it reads the SEALED sources (the three
projection JSONs the dashboards themselves render from) and verifies that
every load-bearing prose number in README.md, PORTFOLIO_REVIEW_BRIEF.md and
PORTFOLIO_INDEX.html still equals what the seal says. Drift → non-zero exit.

It deliberately does NOT try to gate *every* integer in the prose (test
counts, gate counts, dates, calibration judgment spans - most have no single
sealed source). It gates the numbers that (a) have a sealed source and (b)
are load-bearing headline claims, which is exactly where B1 lives. The CHECKS
table below is the whole contract, auditable at a glance; add a row when a new
sealed headline figure lands in the prose.

Rendering convention: the site formats dollars as `(x/1e6).toFixed(1)` (see
PORTFOLIO_INDEX.html `M()`); Python's ``f"{x/1e6:.1f}"`` matches it for every
figure in play, so the gate renders the same strings the browser paints.

Usage:
    python3 scripts/number_gate.py          # check; exit 1 on drift
    python3 scripts/number_gate.py -v       # also print every passing check

Run from the repo root (or anywhere - paths resolve from this file).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ── sealed sources (the same leaves the dashboards render from) ──────────────
RAC_PROJECTION = ROOT / "apps/risk-as-code-agent/outputs/v2_0a/2026-Q3_projection.json"
# the atg projection the landing hero actually fetches (see PORTFOLIO_INDEX.html)
ATG_PROJECTION = ROOT / "apps/agent-trace-gov/outputs/2026-06_atg_projection.json"
HV_PROJECTION = ROOT / "apps/hypervelocity-risk-sim/docs/projection.json"


def _m(x: float) -> str:
    """Dollars → the site's `$NN.NM` string (JS toFixed(1) == Python :.1f here)."""
    return f"${x / 1e6:.1f}M"


def _pct(x: float, whole: float) -> str:
    return f"{100 * x / whole:.2f}%"


def seal() -> dict:
    """The canonical figures, derived from the sealed projections - never typed."""
    rac = json.loads(RAC_PROJECTION.read_text())
    pt = rac["exposure"]["portfolio_total"]
    cf = pt["correlation_model"]["independence_counterfactual"]
    rev = rac["meta"]["archetype_revenue_usd"]
    atg = json.loads(ATG_PROJECTION.read_text())
    hv = json.loads(HV_PROJECTION.read_text())
    reg = hv["domains"]["deployment_cascade"]["comparison"]["regimes"]
    return {
        # residual (net of controls) - the headline distribution, WITH cascade
        "res_p50": _m(pt["p50_usd"]),
        "res_p95": _m(pt["p95_usd"]),          # ← THE headline number
        "res_p99": _m(pt["p99_usd"]),
        "res_p50_pct": _pct(pt["p50_usd"], rev),
        "res_p95_pct": _pct(pt["p95_usd"], rev),
        # inherent (gross) - same year, controls off
        "inh_p50": _m(pt["inherent_p50_usd"]),
        "inh_p95": _m(pt["inherent_p95_usd"]),
        # independence counterfactual - residual P95 with cascade DISABLED
        "res_p95_nocascade": _m(cf["residual_p95"]),
        # integer leaves the prose quotes
        "n_patterns": len(rac["inherent_residual"]["by_pattern"]),
        "atg_findings": atg["meta"]["counts"]["findings_total"],
        "hv_man": reg["traditional"]["metrics"]["detection_time_min"]["value"],
        "hv_ins": reg["risk_as_code"]["metrics"]["detection_time_min"]["value"],
        "rac_p95_usd": pt["p95_usd"],
        "inh_p95_usd": pt["inherent_p95_usd"],
        "atg_findings_int": atg["meta"]["counts"]["findings_total"],
    }


# ── the contract ─────────────────────────────────────────────────────────────
# Each check: (file, human label, compiled regex with ONE capture group, key
# into seal()). The captured substring must equal str(seal()[key]). The regex
# is anchored to a phrase that ONLY occurs in a CURRENT-headline assertion, so
# historical "was $Xm → $Ym" migration notes in the brief are never matched.
def checks(s: dict):
    R = re.compile
    return [
        # ── README.md - the front-door headline ──
        ("README.md", "README residual P95 headline",
         R(r"(\$[\d.]+M) residual P95"), s["res_p95"]),
        ("README.md", "README inherent P95 (same year, controls off)",
         R(r"(\$[\d.]+M) inherent"), s["inh_p95"]),
        ("README.md", "README '14 failure patterns'",
         R(r"\b(\d+) failure patterns\b"), str(s["n_patterns"])),

        # ── PORTFOLIO_REVIEW_BRIEF.md - current-headline assertions only ──
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Current headline' P50",
         R(r"Current headline: P50 (\$[\d.]+M)"), s["res_p50"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Current headline' P95",
         R(r"Current headline: P50 \$[\d.]+M · P95 (\$[\d.]+M)"), s["res_p95"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Current headline' P99",
         R(r"Current headline: P50 \$[\d.]+M · P95 \$[\d.]+M · P99 (\$[\d.]+M)"), s["res_p99"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Current headline' inherent P95",
         R(r"Current headline:.*?inherent P95 (\$[\d.]+M)"), s["inh_p95"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Headline unchanged' P50",
         R(r"Headline unchanged: P50 (\$[\d.]+M)"), s["res_p50"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Headline unchanged' P95",
         R(r"Headline unchanged: P50 \$[\d.]+M · P95 (\$[\d.]+M)"), s["res_p95"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief 'Headline unchanged' P99",
         R(r"Headline unchanged: P50 \$[\d.]+M · P95 \$[\d.]+M · P99 (\$[\d.]+M)"), s["res_p99"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief without-cascade vs with-cascade P95",
         R(r"residual P95\s+(\$[\d.]+M) without cascade vs \$[\d.]+M with"), s["res_p95_nocascade"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief with-cascade (headline) P95",
         R(r"residual P95\s+\$[\d.]+M without cascade vs (\$[\d.]+M) with"), s["res_p95"]),
        ("PORTFOLIO_REVIEW_BRIEF.md", "brief independence-counterfactual P95",
         R(r"independence counterfactual\*\* the projection reports in\s+`exposure\.portfolio_total\.correlation_model` \(residual P95 (\$[\d.]+M)\)"), s["res_p95_nocascade"]),

        # ── PORTFOLIO_INDEX.html - the server-rendered hero (S7) ──
        # initial DOM carries the real numerals (no-JS / failed-fetch reader),
        # and the #strip-snapshot JSON the fetch-fallback consumes.
        ("PORTFOLIO_INDEX.html", "index hero door-rac numeral",
         R(r'data-slot="door-rac"[^>]*>\s*(\$[\d.]+M)\s*<'), s["res_p95"]),
        ("PORTFOLIO_INDEX.html", "index hero inherent context",
         R(r'data-slot="rac-inh"[^>]*>\s*against (\$[\d.]+M) before controls'), s["inh_p95"]),
        ("PORTFOLIO_INDEX.html", "index strip-snapshot rac_p95",
         R(r'"rac_p95":(\d+)'), str(s["rac_p95_usd"])),
        ("PORTFOLIO_INDEX.html", "index strip-snapshot atg_total",
         R(r'"atg_total":(\d+)'), str(s["atg_findings_int"])),
    ]


# Stale tokens the B1 audit caught - a full prose generation behind the seal.
# After the one-time correction these must not reappear ANYWHERE in the two
# docs (they never occur as a legitimate historical "was" value - verified).
FORBIDDEN = {
    "README.md": ["$98.1M"],
    "PORTFOLIO_REVIEW_BRIEF.md": ["$98.1M", "$30.8M", "$156.2M", "$68.4M"],
}


def main(argv) -> int:
    verbose = "-v" in argv or "--verbose" in argv
    s = seal()
    failures = []
    passes = []
    skips = []
    # PORTFOLIO_INDEX.html is gitignored-by-design and only force-added at publish
    # time; if it is absent from a checkout, skip its checks rather than failing.
    OPTIONAL = {"PORTFOLIO_INDEX.html"}

    for fname, label, rx, expected in checks(s):
        if not (ROOT / fname).exists():
            (skips if fname in OPTIONAL else failures).append(
                f"{fname}: {label}: file absent" + (" (optional - skipped)" if fname in OPTIONAL else ""))
            continue
        text = (ROOT / fname).read_text()
        found = rx.findall(text)
        if not found:
            failures.append(f"{fname}: {label}: anchor NOT FOUND "
                            f"(regex {rx.pattern!r}) - prose moved or figure reworded")
            continue
        bad = [f for f in found if f != expected]
        if bad:
            failures.append(f"{fname}: {label}: found {sorted(set(found))!r}, "
                            f"seal says {expected!r}")
        else:
            passes.append(f"{fname}: {label} = {expected}  (×{len(found)})")

    for fname, toks in FORBIDDEN.items():
        if not (ROOT / fname).exists():
            continue
        text = (ROOT / fname).read_text()
        for tok in toks:
            if tok in text:
                n = text.count(tok)
                failures.append(f"{fname}: stale B1 token {tok!r} still present "
                                f"(×{n}) - a headline a generation behind the seal")

    print(f"number_gate: {len(passes)} checks passed, {len(failures)} failed"
          + (f", {len(skips)} skipped" if skips else ""))
    print(f"  seal: residual P95 {s['res_p95']} (headline) · inherent P95 "
          f"{s['inh_p95']} · residual P95 no-cascade {s['res_p95_nocascade']} · "
          f"{s['n_patterns']} patterns · {s['atg_findings']} agent findings · "
          f"detection {s['hv_man']}→{s['hv_ins']} min")
    if verbose:
        for p in passes:
            print(f"  ✓ {p}")
    for sk in skips:
        print(f"  ∅ {sk}")
    for f in failures:
        print(f"  ✗ {f}")
    if failures:
        print("\nDRIFT: prose disagrees with the sealed projection. Re-check against\n"
              "the sealed JSON and correct the prose (never the other way round).")
        return 1
    print("OK - every gated prose number matches the sealed projection.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
