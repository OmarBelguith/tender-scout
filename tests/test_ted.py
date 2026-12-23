import json
from datetime import date
from pathlib import Path

import pytest

from tender_scout.ted import InvalidInput, TedClient, build_query, days_left, normalize

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "search_response.json").read_text())


def fake_transport(payload):
    fake_transport.last = payload
    return FIXTURE


def test_build_query_combines_filters():
    q = build_query(cpv=["72000000"], countries=["DEU", "AUT"], published_since="2026-12-01", keywords=["cloud"])
    assert "classification-cpv IN (72000000)" in q
    assert "place-of-performance IN (DEU AUT)" in q
    assert "publication-date>=20261201" in q
    assert 'FT ~ ("cloud")' in q
    assert q.endswith("SORT BY publication-number DESC")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cpv": ["7200"]},
        {"countries": ["DE"]},
        {"published_since": "01.12.2026"},
        {"keywords": ['cloud") OR (x']},
        {"countries": ["DEU) OR (1=1"]},
    ],
)
def test_build_query_rejects_injection_and_bad_input(kwargs):
    with pytest.raises(InvalidInput):
        build_query(**kwargs)


def test_normalize_picks_readable_title_and_deadline():
    tenders = [normalize(n) for n in FIXTURE["notices"]]
    assert all(t.publication_number for t in tenders)
    assert all(" – " not in t.title for t in tenders)
    assert all(t.url.startswith("https://ted.europa.eu/") for t in tenders)
    assert all(len(t.description) <= 1502 for t in tenders)


def test_client_caps_limit():
    client = TedClient(transport=fake_transport)
    client.search("x", limit=500)
    assert fake_transport.last["limit"] == 50


def test_get_validates_publication_number():
    client = TedClient(transport=fake_transport)
    with pytest.raises(InvalidInput):
        client.get("832181-2026 OR 1=1")


def test_days_left():
    assert days_left("2027-01-05", today=date(2026, 12, 19)) == 17
    assert days_left(None) is None


def test_amounts_in_text_handles_german_and_english_formats():
    from tender_scout.ted import amounts_in_text

    assert amounts_in_text("beläuft sich auf 5.214.955,94 € netto") == [5214955.94]
    assert amounts_in_text("Geschätzter Auftragswert: 847.100 EUR netto") == [847100.0]
    assert amounts_in_text("EUR 1 250 000 maximum") == [1250000.0]
    assert amounts_in_text("Lieferung in 39106 Magdeburg, 3 Jahre") == []


def test_zero_value_is_treated_as_not_stated():
    n = dict(FIXTURE["notices"][0])
    n["estimated-value-lot"] = ["0.00"]
    assert normalize(n).estimated_value is None
