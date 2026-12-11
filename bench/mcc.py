import random
from phevaluator import evaluate_cards as ev
from pftab import PF
R="23456789TJQKA"
def preflop_strength(h):
    a,b=h[0],h[1]
    ra,rb=R.index(a[0]),R.index(b[0])
    if ra<rb: a,b=b,a; ra,rb=rb,ra
    if ra==rb: k=a[0]+b[0]
    else: k=a[0]+b[0]+('s' if a[1]==b[1] else 'o')
    return PF[k]
def equity(hole, board, sims=100, dead=()):
    used=set(hole)|set(board)|set(dead)
    deck=[r+s for r in R for s in "cdhs" if r+s not in used]
    w=0
    need=5-len(board)
    for _ in range(sims):
        s=random.sample(deck, 2+need)
        b=list(board)+s[2:]
        m=ev(*hole,*b); o=ev(s[0],s[1],*b)
        w+= 1 if m<o else (0.5 if m==o else 0)
    return w/sims
def pot_odds(c,p): return c/(p+c)
