"""seal_utils — the two footer-seal flavors, shared by every pipeline step
that legitimately mutates a sealed page after render.

Flavor 1 — PAGE self-hash (risk-as-code-agent's v2_html_report): SHA-256 over
the page's own HTML with the digest slot held at the sentinel
'<<<HASH_INPUT>>>'; the digest is then written into the slot (footer markup
`SHA-256 <code class="mono">…</code>`, no id). Any later edit — nav
injection, the review bundle's static link rewrite — breaks it BY DESIGN, so
each such step must re-seal through reseal(). (The 2026-12-03 cold read
found the shipped rac seal stale: sealed at render, mutated by nav
injection, never recomputed.)

Flavor 2 — PROJECTION seal (portfolio_core.presentation, atg/hv): SHA-256
over the embedded #projection-source payload (stripped), shown at
`id="artefact-seal-value"` and re-verified in-browser by the verify button.
Page edits that leave the payload alone do NOT stale it, so reseal() never
touches it; verify() recomputes it from the embedded payload.

Reproduction recipes, for a reader: flavor 1 — replace every occurrence of
the digest in the file with <<<HASH_INPUT>>> and SHA-256 the UTF-8 bytes;
flavor 2 — SHA-256 the stripped textContent of #projection-source.
"""
from __future__ import annotations

import hashlib
import re
from typing import List, Tuple

SENTINEL = "<<<HASH_INPUT>>>"
# flavor 1: the page self-hash digest, as v2_html_report marks it (no id attr)
_PAGE_SEAL_RE = re.compile(r'SHA-256 <code class="mono">([a-f0-9]{64})</code>')
# flavor 2: the projection seal, as portfolio_core.presentation marks it
_PROJ_SEAL_RE = re.compile(r'id="artefact-seal-value">([a-f0-9]{64})</code>')
_PROJ_SRC_RE = re.compile(
    r'<script[^>]*id="projection-source"[^>]*>(.*?)</script>', re.S)


def seals(html: str) -> List[str]:
    """Distinct PAGE-self-hash digests (flavor 1) present in the page."""
    return list(dict.fromkeys(_PAGE_SEAL_RE.findall(html)))


def verify(html: str) -> List[Tuple[str, bool]]:
    """[(digest, verifies)] across BOTH seal flavors found in the page."""
    out = []
    for d in seals(html):
        h = hashlib.sha256(html.replace(d, SENTINEL).encode("utf-8")).hexdigest()
        out.append((d, h == d))
    proj = _PROJ_SRC_RE.search(html)
    for d in dict.fromkeys(_PROJ_SEAL_RE.findall(html)):
        if proj is None:
            out.append((d, False))
        else:
            h = hashlib.sha256(proj.group(1).strip().encode("utf-8")).hexdigest()
            out.append((d, h == d))
    return out


def reseal(html: str) -> Tuple[str, int]:
    """Recompute every PAGE self-hash (flavor 1) over the page as it now
    stands — the exact inverse of how the renderer seals (every occurrence of
    the stale digest becomes the sentinel, the fresh digest fills every
    slot). Projection seals (flavor 2) are left alone: page edits do not
    change the embedded payload they attest. Returns (html, rewritten)."""
    n = 0
    tmp = "\x00SEAL-SLOT\x00"  # cannot occur in HTML; keeps the tooltip's
    # LITERAL '<<<HASH_INPUT>>>' recipe text out of the digest-slot rewrite
    for d in seals(html):
        slotted = html.replace(d, tmp)
        new = hashlib.sha256(slotted.replace(tmp, SENTINEL).encode("utf-8")).hexdigest()
        if new != d:
            html = slotted.replace(tmp, new)
            n += 1
        else:
            html = slotted.replace(tmp, d)
    return html, n
