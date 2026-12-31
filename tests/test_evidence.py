from tender_scout.evidence import notice_text, quote_found
from tender_scout.ted import Tender


def t(desc):
    return Tender(publication_number="1-2026", title="Citrix Betrieb", buyer="Stadt X", buyer_country="DEU",
                  published="2026-12-01", deadline="2027-01-20", estimated_value=None, currency=None,
                  description=desc, places=["DEU"])


HAY = notice_text(t("Die Citrix-Infrastruktur zur zentralen Bereitstellung von virtuellen Desktops und Anwendungen."))


def test_exact_quote_with_marks_and_case():
    assert quote_found("„Zentralen Bereitstellung von virtuellen Desktops“", HAY)


def test_ellipsis_fragments_must_appear_in_order():
    assert quote_found("Citrix-Infrastruktur … virtuellen Desktops", HAY)
    assert not quote_found("virtuellen Desktops … Citrix-Infrastruktur", HAY)


def test_changed_inflection_is_not_a_quote():
    assert not quote_found("zentrale Bereitstellung von virtuellen Desktops", HAY)


def test_structured_fields_are_quotable():
    assert quote_found("estimated value not stated", HAY)
    assert not quote_found("...", HAY)
