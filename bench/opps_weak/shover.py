"""Preflop: shoves the top half of hands; postflop: calls everything. No pick method (picks 0)."""
import mcc
class Bot:
    def act(self, s):
        if not s["board"]:
            st=mcc.preflop_strength(s["hole"])
            if st>0.5 and "raise" in s["legal"]: return {"action":"raise","amount":s["max_raise"]}
            if s["to_call"]==0: return {"action":"check"}
            return {"action":"call"} if st>0.55 else {"action":"fold"}
        return {"action":"call"} if "call" in s["legal"] else {"action":"check"}
