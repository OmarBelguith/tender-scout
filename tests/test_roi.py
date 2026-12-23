from pilot.roi import break_even_minutes, load, scenarios, to_markdown


def test_every_input_is_tagged_and_sourced():
    for name, x in load().items():
        assert x["kind"] in {"measured", "sourced", "assumption"}, name
        assert len(x["source"]) > 20, name


def test_scenario_a_matches_hand_calculation():
    a = load()
    s = next(iter(scenarios(a).values()))
    # 595 notices x 13.3% skipped x 10 min = 13.2 h; at EUR 58.50/h = EUR 772
    assert round(s["hours_saved"], 1) == 13.2
    assert round(s["eur_saved"]) == 772
    assert break_even_minutes(a) < 1
    assert "assumption" in to_markdown(a)
