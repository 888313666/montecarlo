import random
from phevaluator import evaluate_cards as ev
R="23456789TJQKA"
tab={}
deck=list(range(52))
for a in range(13):
  for b in range(a,13):
    for suited in ([False] if a==b else [True,False]):
      c1=b*4; c2=a*4+(0 if suited else 1)
      rest=[c for c in deck if c not in (c1,c2)]
      w=0.0;N=6000
      for _ in range(N):
        s=random.sample(rest,7)
        m=ev(c1,c2,*s[2:]); o=ev(s[0],s[1],*s[2:])
        w+= 1 if m<o else (0.5 if m==o else 0)
      key=R[b]+R[a]+('s' if suited else ('' if a==b else 'o'))
      tab[key]=round(w/N,3)
print(repr(tab))
