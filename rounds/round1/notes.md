# Round 1 · Bazaar: notes

`main.py` in this folder is c6, the last version of round 1.

## Versions

| Version | What it does | Result |
|---|---|---|
| v3 | Range-weighted Monte Carlo equity, tight-aggressive, Bayesian model of the opponent's market pick | Live: won all 10 laps, beat 45 of 60 opponents, +30.5k chips. VPIP 66 %, PFR 35 %, fold to bet 47 %, −12.1k chips in hands without showdown |
| v4 | v3 calling lighter after the flop, trusting aggressive opponents' bets less | Live: worse against aggressive bots (about 0 instead of +40 bb/100); rolled back |
| c1 | v3 playing loose-aggressive: opens wider, raises more preflop, bets the flop 80 % of the time when checked to | Bench: +25.9 ± 11.5 bb/100 vs v3 |
| c6 | c1 betting for value from 52 % equity and raising from 75 % | Bench: +25.6 ± 10.5 vs v3, +17.0 ± 12.0 vs c1 |

Bench figures are duplicate matches of 50 deals, 80 matches per pairing.

## What we learned

- The leak was passivity, not folding. The loose-aggressive v3 variant beat v3 by 39 bb/100,
  and v3 beat the version that only called lighter (v4) by 25.
- Loose-aggressive play only pays when the whole hand is played that way. Opening wider
  without betting the flop (c2) lost ground, and betting the flop without opening wider (c3)
  barely helped.
- The live field is much stronger than simple equity bots: every version beats those past
  the ±150 cap, so only the v3-style opponents in the pool tell versions apart.

## Candidates

Each file in `candidates/` is a copy of the bot with one `P.update(...)` line at the end.

| File | Change |
|---|---|
| `c1_lag.py` | loose-aggressive preflop and flop bets; became c1 |
| `c2_pflag.py` | the preflop half of c1 only |
| `c3_postlag.py` | the postflop half of c1 only |
| `c4_turnstab.py` | c1, also betting the turn when checked to |
| `c5_nolimp.py` | c1, never limping from the button |
| `c6_thinval.py` | c1, betting from 52 % and raising from 75 %; became c6 |
| `c7_smallstab.py` | c1, smaller flop bets (35 % of the pot) every time |
