# Round 2 · Seesaw

Started 19:47 (11 Dec 2026), 60 min, weight 0.3.
Seed commitment (SHA-256): 8108649164cc70893d61585f328c97f961309402a42d0755e6685097bcdb73f7

The text below is the official rule, copied as given. The "Plain" section that followed it is the same as the plain rules of round 1 (`rules.md` / the Plain section of round 1's rule text) and is not repeated here.

## Seesaw

Everything in the plain rules still applies, except who wins a showdown: at the river each player says high or low, and what both said decides it. There is no market in this round: each player is dealt 2 hole cards again.

### The rule
- The hand is plain hold'em up to the river card.
- Once the river card is dealt, and before the betting on the river, both players say "high" or "low" at the same time.
- What both said is shown to both players at once, before the river is bet.
- The river is then bet as usual. A player who folds loses what it put in, whatever was said.
- If the hand reaches a showdown:
  - both said high: the better hand wins the pot, as in the plain rules;
  - both said low: the worse hand wins the pot. Hands are ranked as always (best five of seven cards); the lower-ranked hand takes it;
  - one said high and the other low: the pot is split, whatever the cards. This is always so: when the calls differ, no showdown has a winner.
- Equal hands split the pot in every case.
- A split pot gives each player its own chips back: the hand scores 0 for both.
- A hand that ends by a fold before the river has no high/low call.
- If both players are all-in before the river, the board is dealt up to the river card, both still say high or low, and the hand goes straight to the showdown: there is no betting on the river.
- A missing or invalid answer is "high".

### Scoring in this round
The all-in rule of the plain rules does not apply: the whole board is dealt before anybody says high or low, so an all-in hand scores its actual result. Everything else about scoring is unchanged.

### What your bot sees

| Method | Called | state holds | Return |
|---|---|---|---|
| `seesaw(self, state)` | Once per hand in which the river is dealt, before the river betting | hand, hole, board (5 cards), pot, button, variant | The str "high" or "low" |

- match_start has `"variant": "seesaw"`.
- The market of the round before is gone: `pick` is no longer called, and market, my_pick, opp_pick and clash are no longer in any state or result. A bot that still reads `state["market"]` raises a KeyError, which is a fault on every decision it happens in. Remove those lines, or read with `state.get("market", [])`.
- `seesaw(self, state)` is called once per hand in which the river card is dealt, right after that card. state has exactly these fields:

| Field | Meaning |
|---|---|
| hand | Number of the deal within this half, from 0 |
| hole | Your two hole cards |
| board | All five board cards |
| pot | The chips in the pot at that moment |
| button | True if you are the button |
| variant | "seesaw" |

- It carries no history, no stacks, no street bets, no legal and no clock_ms. If you need what happened earlier in the hand, keep it from your own act calls.
- Return the string "high" or "low", in lower case.
- A bot without a seesaw method says "high", and that is not a fault.
- A method that raises an exception, returns anything else (None, True, "High", a number) or answers too late also says "high", and that is a fault, counted like an illegal action or a timeout.
- The answer is timed like an action: 100 ms, taken from your time bank.
- Every act(state) of the river betting carries `my_side` (what you said) and `opp_side` (what the opponent said), each "high" or "low". Before the river these two fields are absent.
- on_hand_end(result) carries my_side and opp_side when the call was made. They are absent when it was not: in a hand that ended by a fold before the river.
- delta, showdown, board and opp_hole in on_hand_end are as in the plain rules; delta is 0 after a split.

### Example
```python
import mcc


class Bot:
    def seesaw(self, state):
        strength = mcc.equity(state["hole"], state["board"], sims=200)
        return "high" if strength > 0.5 else "low"

    def act(self, state):
        strength = mcc.equity(state["hole"], state["board"], sims=200)
        if "my_side" in state:
            if state["my_side"] != state["opp_side"]:
                # A showdown would be split: calling cannot lose,
                # folding can.
                free = state["to_call"] == 0
                return {"action": "check" if free else "call"}
            if state["my_side"] == "low":
                strength = 1.0 - strength  # the worse hand wins
        if "raise" in state["legal"] and strength > 0.7:
            return {"action": "raise", "amount": state["min_raise"]}
        if state["to_call"] == 0:
            return {"action": "check"}
        if strength > mcc.pot_odds(state["to_call"], state["pot"]):
            return {"action": "call"}
        return {"action": "fold"}
```
