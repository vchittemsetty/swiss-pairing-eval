"""Run the Swiss pairing evaluation.

Examples
  python run_eval.py                                   # reference + Python baseline only (no API key needed)
  python run_eval.py --provider anthropic --model claude-sonnet-5-5
  python run_eval.py --provider gemini --model gemini-2.5-pro --samples 3

Model replies are cached in results/cache/, so a rerun costs nothing.
A summary is written to results/summary.md and per-round rows to results/rows.csv.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from swiss_eval import baseline, llm
from swiss_eval.rules import check
from swiss_eval.state import load_scenarios

OUT = Path("results")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["anthropic", "gemini"])
    ap.add_argument("--model")
    ap.add_argument("--samples", type=int, default=1, help="model runs per round")
    args = ap.parse_args()

    scenarios = load_scenarios()
    rows: list[dict] = []
    for scn in scenarios:
        rows.append(_row("reference (TD)", scn, check(scn, scn.reference)))
        rows.append(_row("python baseline", scn, check(scn, baseline.pair(scn))))
        if args.provider:
            for s in range(args.samples):
                label = f"{args.provider}:{args.model}"
                try:
                    text = _cached(args.provider, args.model, llm.build_prompt(scn), s)
                    rep = check(scn, llm.parse_reply(text))
                    rows.append(_row(label, scn, rep))
                except Exception as exc:  # unparseable or API error counts as a failure
                    rows.append({"pairer": label, "round": scn.key, "valid": False,
                                 "hard_violations": 1, "error": str(exc)[:120]})

    OUT.mkdir(exist_ok=True)
    keys = sorted({k for r in rows for k in r})
    with open(OUT / "rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    summary = _summary(rows)
    (OUT / "summary.md").write_text(summary)
    print(summary)


def _row(label, scn, rep) -> dict:
    return {"pairer": label, "round": scn.key, **rep.as_row(), "details": "; ".join(rep.hard[:3])}


def _cached(provider, model, prompt, sample) -> str:
    key = hashlib.sha256(f"{provider}|{model}|{sample}|{prompt}".encode()).hexdigest()[:16]
    path = OUT / "cache" / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())["reply"]
    reply = llm.ask(provider, model, prompt)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"provider": provider, "model": model, "prompt": prompt, "reply": reply}))
    return reply


def _summary(rows: list[dict]) -> str:
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r["pairer"], []).append(r)
    lines = [
        "| Pairer | Rounds | Valid | Score gap | Bye excess | Colour repeats | Imbalance | Due-colour misses |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, rs in by.items():
        n = len(rs)
        ok = sum(1 for r in rs if r.get("valid"))
        avg = lambda k: sum(r.get(k, 0) or 0 for r in rs) / n
        lines.append(
            f"| {name} | {n} | {ok}/{n} ({100*ok//n}%) | {avg('score_gap'):.2f} | "
            f"{avg('bye_score_excess'):.2f} | {avg('color_repeats'):.2f} | "
            f"{avg('color_imbalance'):.2f} | {avg('due_color_misses'):.2f} |"
        )
    lines.append("\nSoft measures are averages per round; lower is better.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
