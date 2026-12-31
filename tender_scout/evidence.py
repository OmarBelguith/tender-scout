"""Deterministic check on the model's evidence: every quote must be in the notice.

The skill asks the model to quote the notice. Instead of trusting that rule
(prose), this checks it in code: a quote passes when each fragment between
ellipses appears, in order, in the notice text. Quote marks, case and spacing
are ignored. A quote from the structured fields (value, deadline) is checked
against those fields the same way.
"""

from __future__ import annotations

import re
import unicodedata

from .ted import Tender

_QUOTES = re.compile(r"[\"'„“”‚‘’«»]")
_ELLIPSIS = re.compile(r"\.\.\.|…")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", _QUOTES.sub("", text)).strip().lower()


def notice_text(t: Tender) -> str:
    fields = [t.title, t.description, t.buyer or "",
              f"estimated value: eur {t.estimated_value:,.0f}" if t.estimated_value else "estimated value not stated",
              f"deadline: {t.deadline}" if t.deadline else ""]
    return _norm(" \n ".join(fields))


def quote_found(quote: str, haystack: str) -> bool:
    pos = 0
    fragments = [f.strip(" ,;:-") for f in _ELLIPSIS.split(_norm(str(quote)))]
    fragments = [f for f in fragments if len(f) >= 3]
    if not fragments:
        return False
    for frag in fragments:
        i = haystack.find(frag, pos)
        if i < 0:
            return False
        pos = i + len(frag)
    return True


def check_evidence(evidence: list, tender: Tender) -> dict:
    hay = notice_text(tender)
    missing = [q for q in evidence or [] if not quote_found(q, hay)]
    return {"quotes": len(evidence or []), "unverified": missing}
