"""Client for the TED Search API v3 (EU public procurement notices).

TED notices may be reused for commercial or non-commercial purposes with
attribution (Commission Decision 2011/833/EU). Source: ted.europa.eu.

Inputs are validated before they reach the TED expert query, so a model
calling these tools cannot inject arbitrary query syntax.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any, Callable

import logging

import httpx

from .resilience import RetryableError, RetryPolicy, TokenBucket

log = logging.getLogger("tender_scout.ted")

SEARCH_URL = "https://api.ted.europa.eu/v3/notices/search"
DETAIL_URL = "https://ted.europa.eu/en/notice/-/detail/{number}"

FIELDS = [
    "publication-number",
    "publication-date",
    "notice-type",
    "notice-version",
    "procedure-identifier",
    "notice-title",
    "buyer-name",
    "organisation-country-buyer",
    "place-of-performance",
    "classification-cpv",
    "contract-nature",
    "description-lot",
    "deadline-receipt-tender-date-lot",
    "estimated-value-lot",
    "estimated-value-cur-lot",
]

LANG_PRIORITY = ("eng", "deu", "fra")
MAX_LIMIT = 50
MAX_DESCRIPTION_CHARS = 1500

_CPV = re.compile(r"^\d{8}$")
_COUNTRY = re.compile(r"^[A-Z]{3}$")
_PUBNUM = re.compile(r"^\d{1,8}-\d{4}$")
_KEYWORD = re.compile(r"^[\w\- ]{2,40}$", re.UNICODE)


class InvalidInput(ValueError):
    """Raised when a tool argument would produce an unsafe or invalid query."""


class TedUnavailable(RuntimeError):
    """Raised when TED cannot be reached or answers with an error."""


@dataclass
class Tender:
    publication_number: str
    title: str
    buyer: str
    buyer_country: str | None
    published: str | None
    deadline: str | None
    cpv: list[str] = field(default_factory=list)
    nature: str | None = None
    estimated_value: float | None = None
    currency: str | None = None
    description: str = ""
    description_lang: str | None = None
    places: list[str] = field(default_factory=list)
    url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _pick_lang(value: Any) -> tuple[str, str | None]:
    """Return (text, language) from a TED multilingual field."""
    if value is None:
        return "", None
    if isinstance(value, str):
        return value, None
    if isinstance(value, list):
        return (" ".join(str(v) for v in value), None) if value else ("", None)
    if isinstance(value, dict):
        for lang in LANG_PRIORITY + tuple(sorted(value)):
            if lang in value and value[lang]:
                text = value[lang]
                if isinstance(text, list):
                    text = " ".join(dict.fromkeys(str(t) for t in text))
                return str(text), lang
    return "", None


def _clean_title(raw: str) -> str:
    # TED titles look like "Germany – IT services: ... – Actual title"; keep the last part.
    parts = [p.strip() for p in raw.split(" – ") if p.strip()]
    return parts[-1] if parts else raw.strip()


def _first(values: Any) -> Any:
    if isinstance(values, list):
        return values[0] if values else None
    return values


def _date_only(value: str | None) -> str | None:
    if not value:
        return None
    return value[:10]


def normalize(notice: dict[str, Any]) -> Tender:
    number = notice.get("publication-number", "")
    title, _ = _pick_lang(notice.get("notice-title"))
    buyer, _ = _pick_lang(notice.get("buyer-name"))
    description, desc_lang = _pick_lang(notice.get("description-lot"))
    deadlines = sorted(d for d in notice.get("deadline-receipt-tender-date-lot") or [] if d)
    value = _first(notice.get("estimated-value-lot"))
    try:
        value = float(value) if value is not None else None
    except (TypeError, ValueError):
        value = None
    if value is not None and value <= 0:
        value = None  # TED uses 0.00 as a placeholder for "not stated"
    cpv = list(dict.fromkeys(notice.get("classification-cpv") or []))
    if len(description) > MAX_DESCRIPTION_CHARS:
        description = description[:MAX_DESCRIPTION_CHARS].rstrip() + " …"
    return Tender(
        publication_number=number,
        title=_clean_title(title),
        buyer=buyer.strip(),
        buyer_country=_first(notice.get("organisation-country-buyer")),
        published=_date_only(notice.get("publication-date")),
        deadline=_date_only(deadlines[0]) if deadlines else None,
        cpv=cpv,
        nature=_first(notice.get("contract-nature")),
        estimated_value=value,
        currency=_first(notice.get("estimated-value-cur-lot")),
        description=description.strip(),
        description_lang=desc_lang,
        places=list(dict.fromkeys(notice.get("place-of-performance") or [])),
        url=DETAIL_URL.format(number=number),
    )


def build_query(
    *,
    cpv: list[str] | None = None,
    countries: list[str] | None = None,
    published_since: str | None = None,
    keywords: list[str] | None = None,
    open_only: bool = True,
) -> str:
    """Build a TED expert query from validated parts."""
    clauses: list[str] = []
    if cpv:
        for code in cpv:
            if not _CPV.match(code):
                raise InvalidInput(f"CPV codes are 8 digits, got {code!r}")
        clauses.append(f"classification-cpv IN ({' '.join(cpv)})")
    if countries:
        for c in countries:
            if not _COUNTRY.match(c):
                raise InvalidInput(f"Countries are ISO 3166 alpha-3 like DEU, got {c!r}")
        clauses.append(f"place-of-performance IN ({' '.join(countries)})")
    if published_since:
        try:
            day = date.fromisoformat(published_since)
        except ValueError as exc:
            raise InvalidInput(f"published_since must be YYYY-MM-DD, got {published_since!r}") from exc
        clauses.append(f"publication-date>={day.strftime('%Y%m%d')}")
    if keywords:
        for k in keywords:
            if not _KEYWORD.match(k):
                raise InvalidInput(f"Keywords are 2-40 letters, digits, spaces or dashes, got {k!r}")
        clauses.append("FT ~ (" + " OR ".join(f'"{k}"' for k in keywords) + ")")
    if open_only:
        clauses.append("notice-type IN (cn-standard cn-social cn-desg)")
    if not clauses:
        raise InvalidInput("Give at least one filter")
    return " AND ".join(clauses) + " SORT BY publication-number DESC"


Transport = Callable[[dict[str, Any]], dict[str, Any]]


_BUCKET = TokenBucket(rate=2.0, capacity=4)  # stay well under TED's fair-use limits
_RETRY = RetryPolicy()


def _post_once(payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    try:
        resp = httpx.post(SEARCH_URL, json=payload, timeout=timeout)
    except (httpx.TimeoutException, httpx.TransportError) as exc:
        raise RetryableError(f"TED could not be reached: {exc}") from exc
    if resp.status_code == 429 or resp.status_code >= 500:
        retry_after = resp.headers.get("Retry-After")
        raise RetryableError(
            f"TED answered {resp.status_code}",
            retry_after=float(retry_after) if retry_after and retry_after.isdigit() else None,
        )
    if resp.status_code >= 400:
        # A bad query will not get better on retry.
        raise TedUnavailable(f"TED answered {resp.status_code}: {resp.text[:200]}")
    return resp.json()


def http_transport(payload: dict[str, Any], timeout: float = 30.0) -> dict[str, Any]:
    def attempt() -> dict[str, Any]:
        _BUCKET.acquire()
        return _post_once(payload, timeout)

    def on_retry(n: int, exc: Exception, wait: float) -> None:
        log.warning("TED retry %d after %.2fs: %s", n, wait, exc)

    try:
        return _RETRY.run(attempt, on_retry=on_retry)
    except RetryableError as exc:
        raise TedUnavailable(str(exc)) from exc


class TedClient:
    def __init__(self, transport: Transport = http_transport):
        self._transport = transport

    def search(self, query: str, limit: int = 20) -> list[Tender]:
        limit = max(1, min(int(limit), MAX_LIMIT))
        data = self._transport({"query": query, "fields": FIELDS, "limit": limit})
        return [normalize(n) for n in data.get("notices", [])]

    def get(self, publication_number: str) -> Tender | None:
        if not _PUBNUM.match(publication_number):
            raise InvalidInput(f"Publication numbers look like 832181-2026, got {publication_number!r}")
        found = self.search(f"publication-number={publication_number}", limit=1)
        return found[0] if found else None


def days_left(deadline: str | None, today: date | None = None) -> int | None:
    if not deadline:
        return None
    today = today or datetime.now().date()
    return (date.fromisoformat(deadline) - today).days


_AMOUNT = re.compile(
    r"(?:(?:EUR|€)\s*(?P<pre>\d{1,3}(?:[.\s]\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?))"
    r"|(?:(?P<post>\d{1,3}(?:[.\s]\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*(?:EUR|€|Euro))",
    re.IGNORECASE,
)


def amounts_in_text(text: str, minimum: float = 1000.0) -> list[float]:
    """Euro amounts written in notice text, German or English style (5.214.955,94 € / EUR 847.100)."""
    found = []
    for m in _AMOUNT.finditer(text or ""):
        raw = m.group("pre") or m.group("post")
        num = raw.replace(" ", "").replace(".", "").replace(",", ".")
        try:
            val = float(num)
        except ValueError:
            continue
        if val >= minimum:
            found.append(val)
    return found
