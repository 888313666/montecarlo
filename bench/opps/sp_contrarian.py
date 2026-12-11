import mcc


class Bot:
    def seesaw(self, state):
        e = mcc.equity(state["hole"], state["board"], sims=100)
        return "low" if e > 0.5 else "high"  # inverse of example

    def act(self, state):
        legal = state["legal"]
        e = mcc.equity(state["hole"], state["board"], sims=100) if state["board"] else mcc.preflop_strength(state["hole"])
        if "my_side" in state:
            if state["my_side"] != state["opp_side"]:
                if "raise" in legal:
                    return {"action": "raise", "amount": state["max_raise"]}
                return {"action": "call" if state["to_call"] else "check"}
            if state["my_side"] == "low":
                e = 1.0 - e
        if "raise" in legal and e > 0.7:
            return {"action": "raise", "amount": state["min_raise"]}
        if state["to_call"] == 0:
            return {"action": "check"}
        if e > mcc.pot_odds(state["to_call"], state["pot"]):
            return {"action": "call"}
        return {"action": "fold"}
