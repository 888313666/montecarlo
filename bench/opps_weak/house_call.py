"""Calling station: always calls or checks."""
import random
class Bot:
    def pick(self, s): return random.randrange(3)
    def act(self, s): return {"action":"call"} if "call" in s["legal"] else {"action":"check"}
