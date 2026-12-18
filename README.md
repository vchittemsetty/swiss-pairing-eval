# Can AI pair a chess tournament?

An evaluation of how well large language models follow US Chess Swiss-system pairing rules,
using real data from scholastic tournaments I direct in Arkansas.

## Why

I'm a US Chess tournament director and have run 100+ tournaments. I built my latest
tournament system with Claude, including its Swiss pairing engine, so I needed a way to
check whether AI-written pairings are actually legal. Pairing looks simple but has hard
rules (no rematches, one bye, every player once) and softer ones (score groups, colour balance).
This project turns those rules into an automatic checker and scores AI models against
the pairings a human director actually used.

## Data

`data/tournament_demo.json`: 5 sections of a 4-round tournament (Dec 2026), 92 players,
183 games. **All player names are made up**; scores, ratings, colours and results are real.
Each section at the start of each round is one *scenario* (20 in total).

## What is checked

| Hard rules (must pass) | Soft measures (lower is better) |
|---|---|
| H1 every player paired exactly once | score gap: score difference inside games |
| H2 no unknown players | bye excess: bye given above the lowest eligible score |
| H3 one bye, and only with an odd count | colour repeats: same colour 3 times running |
| H4 no rematches | colour imbalance: more than 2 whites/blacks apart |
| H5 no second bye when avoidable | due-colour misses |

## Run it

```bash
pip install -r requirements.txt
python -m pytest                      # 7 tests
python run_eval.py                    # human reference + Python baseline, no API key needed
set ANTHROPIC_API_KEY=...             # Windows (use export on Mac/Linux)
python run_eval.py --provider anthropic --model claude-sonnet-5-5 --samples 3
```

Model replies are cached in `results/cache/`, so reruns are free. Results go to
`results/summary.md` and `results/rows.csv`.

## Results so far

| Pairer | Rounds | Valid | Score gap | Bye excess | Colour repeats | Imbalance | Due-colour misses |
|---|---|---|---|---|---|---|---|
| reference (TD) | 20 | 20/20 (100%) | 0.78 | 0.00 | 0.10 | 0.00 | 3.30 |
| python baseline | 20 | 20/20 (100%) | 0.82 | 0.00 | 0.60 | 0.25 | 3.00 |
| Claude Sonnet 5.5 (3 samples per round) | 60 | 59/60 (98%) | 0.82 | 0.00 | 0.00 | 0.00 | 1.93 |

Soft measures are averages per round; lower is better. Run on 17 Dec 2026.

### What I found

- **The model never broke a chess rule.** In all 60 attempts there were no rematches,
  no missing or duplicated players and no wrong byes.
- **The one failure was formatting, not chess.** In one round the reply held more than one
  JSON block, so it could not be read. I count that as a failure, because a real tournament
  program would have had nothing to post.
- **Colour handling was better than both the baseline and my own pairings.** The model had no
  colour repeats or imbalances, and missed fewer due colours (1.93 per round, against 3.30
  for the pairings I actually used).
- **Score groups matched the baseline.** The average score gap (0.82) was close to the human
  reference (0.78). Gaps grew in round 4, as expected, once score groups get small.
- **The three samples for the same round were often different.** All were legal, but the
  model is not deterministic. A tournament director would want one repeatable answer, so this
  is a reason to keep a rules checker between the model and the pairing sheet.

### Next steps

- Try other models and smaller ones (Haiku, Gemini) on the same data.
- Test harder cases: withdrawals, late entries, and teammates or siblings who must not meet.
- Ask for structured output, so the formatting failure cannot happen.

## Project layout

```
swiss_eval/state.py     builds each round's state from the game history
swiss_eval/rules.py     the rules checker
swiss_eval/baseline.py  simple deterministic Swiss pairer (non-AI baseline)
swiss_eval/llm.py       prompt, model call and reply parsing
run_eval.py             runs everything and writes the summary
tests/                  unit tests, including "the real pairings are legal"
```

## Limits

The checker covers the main rules, not every US Chess variation (for example
transpositions and accelerated pairings). The due-colour rule is simplified, which is why
even the human reference shows some misses.
