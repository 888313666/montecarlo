import random
from phevaluator import evaluate_cards as ev
import mcc
R="23456789TJQKA"
DECK=[r+s for r in R for s in "cdhs"]
def eq_known(hole, board, known, dead, sims=250):
    used=set(hole)|set(board)|set(dead)|({known} if known else set())
    deck=[c for c in DECK if c not in used]
    w=0; need=5-len(board)
    for _ in range(sims):
        k=1 if known else 2
        s=random.sample(deck,k+need)
        opp=[known,s[0]] if known else s[:2]
        b=list(board)+s[k:]
        m=ev(*hole,*b); o=ev(*opp,*b)
        w+=1 if m<o else (0.5 if m==o else 0)
    return w/sims
class Bot:
    def pick(self, state):
        mine, market = state["hole"][0], state["market"]
        sc=[mcc.preflop_strength([mine,c]) for c in market]
        best=max(range(3),key=lambda i:sc[i])
        # avoid likely clash on the obviously best card sometimes
        return best
    def act(self, s):
        hole,board=s["hole"],s["board"]; L=s["legal"]
        mk=s.get("market",[]); known=None
        if mk and s.get("clash") is False: known=mk[s["opp_pick"]]
        dead=[c for c in mk if c not in hole and c!=known]
        e=eq_known(hole,board,known,dead,sims=200 if board else 300)
        pot,tc=s["pot"],s["to_call"]
        def Rz(x): return {"action":"raise","amount":int(max(s["min_raise"],min(s["max_raise"],x)))}
        if not board:
            if "raise" in L:
                if e>0.70: return Rz(s["max_raise"]) if s["opp_street_bet"]>6 else Rz(s["opp_street_bet"]*3)
                if e>0.55 and s["opp_street_bet"]<=2: return Rz(6)
            if tc==0: return {"action":"check"}
            return {"action":"call"} if e>tc/(pot+tc)+0.05 else {"action":"fold"}
        if tc==0:
            if "raise" in L:
                if e>0.75: return Rz(pot*0.8)
                if e>0.6: return Rz(pot*0.55)
                if len(board)==3 and random.random()<0.45: return Rz(pot*0.5)
            return {"action":"check"}
        if "raise" in L and e>0.82: return Rz(s["opp_street_bet"]+pot+tc)
        return {"action":"call"} if e>tc/(pot+tc)+0.03 else {"action":"fold"}
