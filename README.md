# Monte Carlo Cup bot

Heads-up no-limit hold'em bot for the Monte Carlo Cup. The platform takes one Python file: `main.py`.

## Layout

| Path | What it holds |
|---|---|
| `main.py` | the bot being worked on; submit this file |
| `rules.md` | the platform rules, the same in every round |
| `rounds/roundN/` | one folder per round: its rule (`roundN.md`), the round's final bot (`main.py`), notes and tuning candidates |
| `bench/` | local benchmark: match engine, opponent pool, and how to run it (see `bench/README.md`) |

## Each round

1. Save the round's rule as `rounds/roundN/roundN.md`.
2. Add the rule to `bench/engine.py` and adapt `main.py`. Read the round's own state fields
   with `state.get(...)`, because they disappear in the next round.
3. Compare the new version against the pool with `bench/bench.py` before submitting it.
4. When the round ends, copy the submitted `main.py` to `rounds/roundN/main.py`.
   From then on the bench pool includes it as `roundN`.
