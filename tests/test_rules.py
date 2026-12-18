from swiss_eval import baseline, llm
from swiss_eval.rules import check, due_color
from swiss_eval.state import PlayerState, Scenario, load_scenarios


def make(players, rnd=2):
    return Scenario("Test", rnd, {p.id: p for p in players}, [])


def test_due_color():
    assert due_color("") is None
    assert due_color("W") == "B"
    assert due_color("WB") == "W"
    assert due_color("WW") == "B"
    assert due_color("-W") == "B"


def test_good_round_is_valid():
    a = PlayerState("a", "A", 900, 1.0, ["W"], ["c"])
    b = PlayerState("b", "B", 800, 1.0, ["B"], ["d"])
    c = PlayerState("c", "C", 700, 0.0, ["B"], ["a"])
    d = PlayerState("d", "D", 600, 0.0, ["W"], ["b"])
    rep = check(make([a, b, c, d]), [("b", "a"), ("c", "d")])
    assert rep.valid
    assert rep.score_gap == 0
    assert rep.due_color_misses == 0


def test_rematch_and_missing_player_are_caught():
    a = PlayerState("a", "A", 900, 1.0, ["W"], ["b"])
    b = PlayerState("b", "B", 800, 0.0, ["B"], ["a"])
    c = PlayerState("c", "C", 700, 0.0)
    d = PlayerState("d", "D", 600, 0.0)
    rep = check(make([a, b, c, d]), [("a", "b")])
    assert any(h.startswith("H4") for h in rep.hard)
    assert any("c not paired" in h for h in rep.hard)


def test_second_bye_is_caught():
    a = PlayerState("a", "A", 900, 1.0, ["-"], [], had_bye=True)
    b = PlayerState("b", "B", 800, 0.0)
    c = PlayerState("c", "C", 700, 0.0)
    rep = check(make([a, b, c]), [("b", "c"), ("a", None)])
    assert any(h.startswith("H5") for h in rep.hard)


def test_real_tournament_pairings_pass_hard_rules():
    """The pairings actually used at the tournament should be legal."""
    for scn in load_scenarios():
        rep = check(scn, scn.reference)
        assert rep.valid, (scn.key, rep.hard)


def test_baseline_is_always_legal():
    for scn in load_scenarios():
        rep = check(scn, baseline.pair(scn))
        assert rep.valid, (scn.key, rep.hard)


def test_parse_reply():
    text = 'Here you go: {"games":[{"white":"a","black":"b"}],"bye":"c"}'
    assert llm.parse_reply(text) == [("a", "b"), ("c", None)]
