"""Random legal action with a random raise size."""
import random
class Bot:
    def pick(self, s): return random.randrange(3)
    def act(self, s):
        a=random.choice(s["legal"])
        if a=="raise": return {"action":"raise","amount":random.randint(s["min_raise"],s["max_raise"])}
        return {"action":a}
