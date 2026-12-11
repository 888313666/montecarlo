import random
import mcc


class Bot:
    def seesaw(self, state):
        e = mcc.equity(state["hole"], state["board"], sims=100)
        return "high" if e > 0.5 else "low"

    def act(self, state):
        legal = state["legal"]
        tc = state["to_call"]
        if "my_side" in state and state["my_side"] == state["opp_side"] and "raise" in legal:
            e = mcc.equity(state["hole"], state["board"], sims=100)
            if state["my_side"] == "low":
                e = 1.0 - e
            if e > 0.5 or random.random() < 0.5:
                amt = max(state["min_raise"], min(state["max_raise"], state["pot"]))
                return {"action": "raise", "amount": int(amt)}
        if tc == 0:
            return {"action": "check"}
        return {"action": "call"}  # calls everything
