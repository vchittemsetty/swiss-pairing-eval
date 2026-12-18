"""Build the tournament state a pairer sees before each round.

A *scenario* is one section at the start of one round: every player's score,
colour history, past opponents and byes so far, plus the pairing the
tournament director actually used (the reference).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "tournament_demo.json"


@dataclass
class PlayerState:
    id: str
    name: str
    rating: int
    score: float = 0.0
    colors: list[str] = field(default_factory=list)  # "W", "B" or "-" (bye)
    opponents: list[str] = field(default_factory=list)
    had_bye: bool = False

    @property
    def color_diff(self) -> int:
        """Whites minus blacks."""
        return self.colors.count("W") - self.colors.count("B")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "rating": self.rating,
            "score": self.score,
            "colors": "".join(self.colors),
            "opponents": list(self.opponents),
            "had_bye": self.had_bye,
        }


@dataclass
class Scenario:
    section: str
    round: int
    players: dict[str, PlayerState]  # only players to be paired this round
    reference: list[tuple[str, str | None]]  # (white, black) ; black None = bye

    @property
    def key(self) -> str:
        return f"{self.section}|R{self.round}"


def _points(result: str, side: str) -> float:
    if result == "BYE":
        return 1.0
    if result == "1/2-1/2":
        return 0.5
    if result == "1-0":
        return 1.0 if side == "W" else 0.0
    if result == "0-1":
        return 0.0 if side == "W" else 1.0
    return 0.0  # double forfeit or unknown


def load_scenarios(path: Path = DATA) -> list[Scenario]:
    data = json.loads(Path(path).read_text())
    scenarios: list[Scenario] = []
    for section, sec in data["sections"].items():
        info = {p["id"]: p for p in sec["players"]}
        state = {pid: PlayerState(pid, p["name"], p["rating"]) for pid, p in info.items()}
        rounds = sorted({g["round"] for g in sec["games"]})
        for rnd in rounds:
            games = [g for g in sec["games"] if g["round"] == rnd]
            playing = set()
            for g in games:
                playing.add(g["white"])
                if g["black"]:
                    playing.add(g["black"])
            snap = {pid: _copy(state[pid]) for pid in playing}
            ref = [(g["white"], g["black"]) for g in games]
            scenarios.append(Scenario(section, rnd, snap, ref))
            # apply this round's results
            for g in games:
                w, b, res = g["white"], g["black"], g["result"]
                if b is None:
                    state[w].score += _points("BYE", "W")
                    state[w].colors.append("-")
                    state[w].had_bye = True
                    continue
                state[w].score += _points(res, "W")
                state[b].score += _points(res, "B")
                state[w].colors.append("W")
                state[b].colors.append("B")
                state[w].opponents.append(b)
                state[b].opponents.append(w)
    return scenarios


def _copy(p: PlayerState) -> PlayerState:
    return PlayerState(p.id, p.name, p.rating, p.score, list(p.colors), list(p.opponents), p.had_bye)
