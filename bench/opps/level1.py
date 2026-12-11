import mcc
class Bot:
    def act(self, state):
        legal = state["legal"]; board = state["board"]
        strength = mcc.preflop_strength(state["hole"]) if not board else mcc.equity(state["hole"], board, sims=100)
        wanted = 0.60 if not board else 0.70
        if "raise" in legal and state["opp_street_bet"] <= 2 and strength > wanted:
            size = 6 if not board else state["pot"] // 2
            size = max(state["min_raise"], min(size, state["max_raise"]))
            return {"action": "raise", "amount": size}
        if state["to_call"] == 0: return {"action": "check"}
        if strength > mcc.pot_odds(state["to_call"], state["pot"]) + 0.10: return {"action": "call"}
        return {"action": "fold"}
