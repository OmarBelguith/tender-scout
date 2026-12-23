from datetime import date

from tender_scout.gates import check, final_decision
from tender_scout.ted import Tender

PROFILE = {
    "min_days_to_prepare_bid": 10,
    "contract_value_eur": {"min": 50000, "max": 3000000},
    "delivery_countries": ["DEU", "AUT"],
    "gate_keywords": {"not_offered": ["SAP", "S/4HANA"], "missing_certifications": ["C5"]},
}
TODAY = date(2026, 12, 21)


def tender(**kw):
    base = dict(publication_number="1-2026", title="Cloud migration", buyer="Stadt X", buyer_country="DEU",
                published="2026-12-10", deadline="2027-01-20", estimated_value=400000.0, currency="EUR",
                description="Migration nach Azure", places=["DE300", "DEU"])
    base.update(kw)
    return Tender(**base)


def outcomes(report):
    return {r.gate: r.outcome for r in report.results}


def test_clean_tender_passes_every_gate():
    r = check(tender(), PROFILE, TODAY)
    assert not r.hard_fail and set(outcomes(r).values()) == {"pass"}


def test_structured_facts_fail_hard():
    assert outcomes(check(tender(deadline="2026-12-28"), PROFILE, TODAY))["deadline"] == "fail"
    assert outcomes(check(tender(deadline="2026-12-01"), PROFILE, TODAY))["deadline"] == "fail"
    assert outcomes(check(tender(estimated_value=9_000_000.0), PROFILE, TODAY))["value"] == "fail"
    assert outcomes(check(tender(places=["FRA"]), PROFILE, TODAY))["country"] == "fail"


def test_missing_facts_are_unknown_not_failures():
    r = check(tender(deadline=None, estimated_value=None, places=[]), PROFILE, TODAY)
    assert not r.hard_fail
    assert {outcomes(r)[g] for g in ("deadline", "value", "country")} == {"unknown"}


def test_keywords_flag_but_do_not_fail():
    r = check(tender(description="Betrieb von SAP S/4HANA, BSI C5 Testat erforderlich"), PROFILE, TODAY)
    o = outcomes(r)
    assert o["service_offered"] == "flag" and o["certifications"] == "flag" and not r.hard_fail


def test_keyword_match_is_whole_word():
    r = check(tender(description="Wir suchen SAPIENT Berater und ein C50 Gerät"), PROFILE, TODAY)
    assert not r.flags


def test_model_cannot_override_a_hard_fail():
    r = check(tender(deadline="2026-12-24"), PROFILE, TODAY)
    assert final_decision(r, "bid") == "no-bid"


def test_flags_downgrade_bid_to_review_and_bad_output_is_review():
    r = check(tender(description="SAP Betrieb"), PROFILE, TODAY)
    assert final_decision(r, "bid") == "review"
    assert final_decision(check(tender(), PROFILE, TODAY), "definitely bid!!") == "review"


def test_value_written_in_text_is_read_when_field_is_empty():
    big = tender(estimated_value=None, description="Gesamthöchstmenge von 6.672.219,50 € netto")
    assert outcomes(check(big, PROFILE, TODAY))["value"] == "flag"
    ok = tender(estimated_value=None, description="Geschätzter Auftragswert: 847.100 EUR netto")
    assert outcomes(check(ok, PROFILE, TODAY))["value"] == "pass"
