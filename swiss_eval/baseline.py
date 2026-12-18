"""A small deterministic Swiss pairer, used as a non-AI baseline.

Method (simplified US Chess / Dutch style):
  1. Give the bye to the lowest-scored, lowest-rated player without a bye.
  2. Sort by score, then rating. Within each score group pair top half
     against bottom half; odd players float down to the next group.
  3. Avoid rematches with a backtracking search.
  4. Give colours by who is due (balance first, then alternation).
"""
from __future__ import annotations

from .rules import Pairing, due_color
from .state import PlayerState, Scenario


def pair(scn: Scenario) -> Pairing:
    players = list(scn.players.values())
    result: Pairing = []
    if len(players) % 2 == 1:
        pool = [p for p in players if not p.had_bye] or players
        bye = min(pool, key=lambda p: (p.score, p.rating, p.id))
        result.append((bye.id, None))
        players = [p for p in players if p.id != bye.id]

    order = sorted(players, key=lambda p: (-p.score, -p.rating, p.id))
    games = _search(order, True) or _search(order, False) or []
    for a, b in games:
        result.append(_colors(a, b))
    return result


def _search(order: list[PlayerState], prefer_groups: bool):
    if not order:
        return []
    first, rest = order[0], order[1:]
    same = [p for p in rest if p.score == first.score]
    half = len(same) // 2 if same else 0
    # try the "slide" opponent first (top half v bottom half), then the others
    candidates = same[half:] + same[:half] + [p for p in rest if p.score != first.score]
    if not prefer_groups:
        candidates = rest
    for opp in candidates:
        if opp.id in first.opponents:
            continue
        remaining = [p for p in rest if p.id != opp.id]
        sub = _search(remaining, prefer_groups)
        if sub is not None:
            return [(first, opp)] + sub
    return None


def _colors(a: PlayerState, b: PlayerState) -> tuple[str, str]:
    da, db = due_color("".join(a.colors)), due_color("".join(b.colors))
    if da == "W" and db != "W":
        return (a.id, b.id)
    if db == "W" and da != "W":
        return (b.id, a.id)
    if da == "B" and db != "B":
        return (b.id, a.id)
    if db == "B" and da != "B":
        return (a.id, b.id)
    # both due the same: give the higher-ranked player their due colour
    higher, lower = (a, b) if (a.score, a.rating) >= (b.score, b.rating) else (b, a)
    want = due_color("".join(higher.colors)) or "W"
    return (higher.id, lower.id) if want == "W" else (lower.id, higher.id)
