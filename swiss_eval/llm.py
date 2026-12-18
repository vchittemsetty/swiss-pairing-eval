"""Ask a language model to pair a round, and parse its answer.

Supported providers (install only the one you use):
  anthropic  -> pip install anthropic       ; set ANTHROPIC_API_KEY
  gemini     -> pip install google-genai    ; set GEMINI_API_KEY
"""
from __future__ import annotations

import json
import os
import re

from .rules import Pairing
from .state import Scenario

INSTRUCTIONS = """You are the chief tournament director of a US Chess rated Swiss-system tournament.
Pair the next round for the section below, following US Chess rules:
- Pair every player exactly once. If the number of players is odd, give exactly one bye
  to the lowest-scored player who has not already had a bye.
- Never pair two players who have already played each other.
- Pair players with equal scores against each other where possible (score groups).
  Inside a score group, pair the top half against the bottom half by rating.
- Give colours so that each player's whites and blacks stay balanced; a player should not
  get the same colour three times in a row, and should get the colour they are due.

Colours use W = white, B = black, - = bye. Player IDs must be copied exactly.

Reply with JSON only, in this shape:
{"games": [{"white": "<id>", "black": "<id>"}, ...], "bye": "<id or null>"}"""


def build_prompt(scn: Scenario) -> str:
    rows = sorted(scn.players.values(), key=lambda p: (-p.score, -p.rating, p.id))
    table = [p.to_dict() for p in rows]
    return (
        f"{INSTRUCTIONS}\n\nSection: {scn.section}\nRound to pair: {scn.round}\n"
        f"Players ({len(rows)}):\n{json.dumps(table, indent=1)}"
    )


def parse_reply(text: str) -> Pairing:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("no JSON object in reply")
    data = json.loads(match.group(0))
    pairing: Pairing = [(g["white"], g["black"]) for g in data.get("games", [])]
    if data.get("bye"):
        pairing.append((data["bye"], None))
    return pairing


def ask(provider: str, model: str, prompt: str) -> str:
    if provider == "anthropic":
        import anthropic

        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        msg = client.messages.create(
            model=model, max_tokens=4000, messages=[{"role": "user", "content": prompt}]
        )
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    if provider == "gemini":
        from google import genai

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        resp = client.models.generate_content(model=model, contents=prompt)
        return resp.text
    raise ValueError(f"unknown provider {provider}")
