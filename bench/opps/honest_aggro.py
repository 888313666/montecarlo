import mcc
class Bot:
    def pick(self, state):
        mine, market = state["hole"][0], state["market"]
        return max(range(3), key=lambda i: mcc.preflop_strength([mine, market[i]]))
    def act(self, s):
        hole,board=s["hole"],s["board"]
        dead=[c for c in s.get("market",[]) if c not in hole]
        e=mcc.preflop_strength(hole) if not board else mcc.equity(hole,board,sims=150,dead=dead)
        L=s["legal"]
        if "raise" in L and e>0.5:
            amt=s["opp_street_bet"]+ (s["pot"]+s["to_call"])*(1.0 if e>0.65 else 0.6)
            if e>0.8: amt=s["max_raise"]
            return {"action":"raise","amount":int(max(s["min_raise"],min(s["max_raise"],amt)))}
        if s["to_call"]==0: return {"action":"check"}
        if e>mcc.pot_odds(s["to_call"],s["pot"]): return {"action":"call"}
        return {"action":"fold"}
