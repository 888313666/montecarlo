import mcc, random
class Bot:
    def pick(self, state):
        mine, market = state["hole"][0], state["market"]
        return max(range(3), key=lambda i: mcc.preflop_strength([mine, market[i]]))
    def act(self, s):
        hole,board=s["hole"],s["board"]; L=s["legal"]
        dead=[c for c in s.get("market",[]) if c not in hole]
        def R(x): return {"action":"raise","amount":int(max(s["min_raise"],min(s["max_raise"],x)))}
        if not board:
            e=mcc.preflop_strength(hole)
            if "raise" in L:
                if e>0.66: return R(s["opp_street_bet"]*3+2) if s["opp_street_bet"]<15 else R(s["max_raise"])
                if s["opp_street_bet"]<=2 and e>0.48: return R(6)
            if s["to_call"]==0: return {"action":"check"}
            return {"action":"call"} if e>mcc.pot_odds(s["to_call"],s["pot"])+0.08 else {"action":"fold"}
        e=mcc.equity(hole,board,sims=150,dead=dead)
        if s["to_call"]==0:
            if "raise" in L and (e>0.6 or (e<0.35 and random.random()<0.4) or (len(board)==3 and random.random()<0.5)):
                return R(s["pot"]*0.7)
            return {"action":"check"}
        if "raise" in L and (e>0.8 or (random.random()<0.08)): return R(s["opp_street_bet"]+ (s["pot"]+s["to_call"]))
        return {"action":"call"} if e>mcc.pot_odds(s["to_call"],s["pot"])+0.03 else {"action":"fold"}
