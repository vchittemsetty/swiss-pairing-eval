"""Check a proposed round of pairings against the main US Chess Swiss rules.

Hard rules (any violation makes the pairing unusable at a real tournament):
  H1  every player is paired exactly once (or gets the bye)
  H2  no unknown player IDs
  H3  a bye only when the player count is odd, and at most one
  H4  no rematches
  H5  no second bye for a player when someone else could take it

Soft measures (lower is better; a good TD keeps them near the reference):
  score_gap        sum of score differences inside each game (score groups)
  bye_score_excess how far above the lowest eligible score the bye went
  color_repeats    players given the same colour three times running
  color_imbalance  players ending more than 2 whites/blacks apart
  due_color_misses players who did not get the colour they were due
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .state import Scenario

Pairing = list[tuple[str, str | None]]


@dataclass
class Report:
    hard: list[str] = field(default_factory=list)
    score_gap: float = 0.0
    bye_score_excess: float = 0.0
    color_repeats: int = 0
    color_imbalance: int = 0
    due_color_misses: int = 0

    @property
    def valid(self) -> bool:
        return not self.hard

    def as_row(self) -> dict:
        return {
            "valid": self.valid,
            "hard_violations": len(self.hard),
            "score_gap": round(self.score_gap, 2),
            "bye_score_excess": round(self.bye_score_excess, 2),
            "color_repeats": self.color_repeats,
            "color_imbalance": self.color_imbalance,
            "due_color_misses": self.due_color_misses,
        }


def due_color(colors: str) -> str | None:
    """Colour a player is due: balance first, then alternate from last game."""
    played = [c for c in colors if c in "WB"]
    diff = played.count("W") - played.count("B")
    if diff > 0:
        return "B"
    if diff < 0:
        return "W"
    if played:
        return "B" if played[-1] == "W" else "W"
    return None


def check(scn: Scenario, pairing: Pairing) -> Report:
    rep = Report()
    players = scn.players
    seen: dict[str, int] = {}
    byes = []
    for white, black in pairing:
        for pid in (white, black):
            if pid is None:
                continue
            if pid not in players:
                rep.hard.append(f"H2 unknown player {pid}")
                continue
            seen[pid] = seen.get(pid, 0) + 1
        if black is None:
            byes.append(white)
    for pid in players:
        n = seen.get(pid, 0)
        if n == 0:
            rep.hard.append(f"H1 {pid} not paired")
        elif n > 1:
            rep.hard.append(f"H1 {pid} paired {n} times")

    odd = len(players) % 2 == 1
    if len(byes) > 1:
        rep.hard.append(f"H3 {len(byes)} byes")
    if byes and not odd:
        rep.hard.append("H3 bye given with an even number of players")
    if odd and not byes:
        rep.hard.append("H3 odd number of players but no bye")

    eligible = [p for p in players.values() if not p.had_bye]
    for b in byes:
        if b in players and players[b].had_bye and eligible:
            rep.hard.append(f"H5 {b} gets a second bye")
        if b in players:
            pool = eligible or list(players.values())
            low = min(p.score for p in pool)
            rep.bye_score_excess += max(0.0, players[b].score - low)

    for white, black in pairing:
        if black is None or white not in players or black not in players:
            continue
        w, b = players[white], players[black]
        if black in w.opponents:
            rep.hard.append(f"H4 rematch {white} v {black}")
        rep.score_gap += abs(w.score - b.score)
        for p, got in ((w, "W"), (b, "B")):
            hist = "".join(p.colors)
            played = [c for c in hist if c in "WB"]
            if len(played) >= 2 and played[-1] == played[-2] == got:
                rep.color_repeats += 1
            diff = played.count("W") - played.count("B") + (1 if got == "W" else -1)
            if abs(diff) > 2:
                rep.color_imbalance += 1
            due = due_color(hist)
            if due and due != got:
                rep.due_color_misses += 1
    return rep
