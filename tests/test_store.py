import json

from tender_scout.store import NoticeStore


def notice(number, ntype="cn-standard", proc="p1", deadline="2027-01-10", **extra):
    n = {
        "publication-number": number,
        "notice-type": ntype,
        "procedure-identifier": proc,
        "publication-date": "2026-12-10+01:00",
        "deadline-receipt-tender-date-lot": [deadline + "+01:00"] if deadline else [],
    }
    n.update(extra)
    return n


def test_rerun_is_idempotent_and_audited():
    store = NoticeStore()
    first = store.ingest([notice("1-2026"), notice("2-2026", proc="p2")], run_id="r1")
    again = store.ingest([notice("1-2026"), notice("2-2026", proc="p2")], run_id="r2")
    assert (first.inserted, again.inserted, again.unchanged) == (2, 0, 2)
    assert store.db.execute("SELECT COUNT(*) FROM notices").fetchone()[0] == 2
    assert [a["action"] for a in store.audit("r2")] == ["unchanged", "unchanged"]


def test_duplicates_within_one_batch_count_once():
    store = NoticeStore()
    report = store.ingest([notice("1-2026"), notice("1-2026")])
    assert (report.inserted, report.unchanged) == (1, 1)


def test_changed_content_is_an_update_not_a_new_row():
    store = NoticeStore()
    store.ingest([notice("1-2026", deadline="2027-01-10")])
    report = store.ingest([notice("1-2026", deadline="2027-01-20")])
    assert report.updated == 1
    assert store.procedure_status("p1")["deadline"] == "2027-01-20"


def test_late_award_before_contract_notice_still_resolves_to_awarded():
    store = NoticeStore()
    store.ingest([notice("9-2026", ntype="can-standard", deadline=None)])
    assert store.procedure_status("p1")["status"] == "awarded"
    assert store.procedure_status("p1")["has_contract_notice"] is False
    store.ingest([notice("1-2026")])  # the call for tenders arrives later
    status = store.procedure_status("p1")
    assert status["status"] == "awarded" and status["has_contract_notice"] is True
    assert store.open_procedures() == []


def test_corrigendum_moves_the_deadline():
    store = NoticeStore()
    store.ingest([notice("1-2026", deadline="2027-01-10"), notice("2-2026", ntype="corr", deadline="2027-01-24",
                                                                    **{"publication-date": "2026-12-15+01:00"})])
    assert store.procedure_status("p1")["deadline"] == "2027-01-24"


def test_schema_drift_is_recorded_not_fatal():
    store = NoticeStore()
    drifted = {"publication-number": "5-2026", "notice-type": "brand-new-type"}
    report = store.ingest([drifted, {"no": "number"}], run_id="r1")
    assert (report.inserted, report.rejected, report.flagged_unknown_type, report.with_missing_fields) == (1, 1, 1, 1)
    row = store.db.execute("SELECT missing_fields, unknown_type FROM notices").fetchone()
    assert "procedure-identifier" in json.loads(row["missing_fields"]) and row["unknown_type"] == 1
    reasons = [a["reason"] for a in store.audit("r1")]
    assert "unknown notice-type" in reasons[0]
    assert reasons[1] == "no publication-number"


def test_failed_run_leaves_store_unchanged():
    store = NoticeStore()

    def exploding():
        yield notice("1-2026")
        raise RuntimeError("network died mid-run")

    try:
        store.ingest(exploding())
    except RuntimeError:
        pass
    assert store.db.execute("SELECT COUNT(*) FROM notices").fetchone()[0] == 0
