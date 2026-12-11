"""Raises 60% of the time (pot or all-in), never folds."""
import random
class Bot:
    def pick(self, s): return random.randrange(3)
    def act(self, s):
        if "raise" in s["legal"] and random.random()<0.6:
            return {"action":"raise","amount":s["max_raise"] if random.random()<0.3 else max(s["min_raise"],min(s["max_raise"],s["pot"]))}
        return {"action":"call"} if "call" in s["legal"] else {"action":"check"}
