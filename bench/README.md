# Local benchmark

A local copy of the platform's match format, used to compare versions of the bot
before submitting. Only `main.py` is ever submitted; nothing here is needed by the bot.

## Setup

```
python3 -m venv .venv
.venv/bin/pip install -r bench/requirements.txt
```

## Run

From the repository root:

```
.venv/bin/python bench/bench.py main.py                        # vs the whole pool, 30 matches each
.venv/bin/python bench/bench.py main.py -m 80 -o v3,round1     # head-to-head, more matches
.venv/bin/python bench/bench.py main.py -v plain               # the game without any extra rule
.venv/bin/python bench/bench.py main.py -m 4 -o bench/opps_weak/house_random.py,bench/opps_weak/maniac.py
```

| Option | Meaning |
|---|---|
| `-m` | matches per opponent (default 30) |
| `-n` | deals per match (default 50, the settlement size; a lap is 20) |
| `-o` | comma list of opponents: pool names or `.py` paths (default: the whole pool) |
| `-v` | rule set: `bazaar` (round 1, default), `plain` (the warm-up game) or `seesaw` (round 2) |

Each match is a duplicate: every deal is played twice, with the two bots swapping seats
and cards, as on the platform. It runs on 11 processes. Columns:

| Column | Meaning |
|---|---|
| bb/100, se | result for the candidate and its standard error over the matches |
| vpip, pfr | % of hands the candidate put money in voluntarily / raised preflop |
| f2b | % of postflop bets faced that the candidate folded |
| sd, nosd | chips won in hands with / without a showdown |
| foldL | chips lost in hands the candidate folded |
| clk | lowest time bank left in any half, in ms (it starts at 15 ms × deals + 500 ms) |
| flt | faults: late, illegal or crashed answers |

`CAPPED MEAN` clips each opponent's result to ±150, as the round score does.

## Opponents

- The pool is every bot in `opps/` plus the final bot of each finished round,
  `rounds/<round>/main.py`, listed under the round's name (`round1`, ...).
- In `opps/`, `v3` is the first submitted version. The `v3_*` files are style variants of v3
  (aggro, lag, loose, nit), and `c1` is the first loose-aggressive version. There are also
  four simpler equity bots: `honest_aggro`, `level1`, `smart_llm` and `tag_bluffer`.
- `opps_weak/` holds house-style bots (calling station, random, always-raise, maniac, shover,
  the rules' example). Every version beats them past the ±150 cap, so they only catch
  crashes and timing problems. They are not in the default pool.

A variant is a copy of `main.py` with one line appended, which overrides the
thresholds in its `P` dict:

```
P.update(dict(bet_val=0.52, raise_e=0.75))
```

## A new round

When a round brings a new rule, add it to `engine.py`: its name in `VARIANTS`, the
dealing in `deal_holes()` and the round's state fields in `extra_fields()`. The
docstring at the top of `engine.py` says where.

## Notes

- `mcc.py` stands in for the platform's `mcc` helper so that the opponents can import it.
  Its `preflop_strength` reads `pftab.py`, a table of each starting hand's chance against a
  random hand (6,000 trials per hand); `make_pftable.py` regenerates it.
- Times are measured on this machine and the platform may be slower. All-in hands are scored
  on the real board, whereas the platform scores them on the average over the possible
  boards, so the local results are noisier.
