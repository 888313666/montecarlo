"""Always raises pot-size when it can, otherwise calls; always picks market card 0."""
class Bot:
    def pick(self, s): return 0
    def act(self, s):
        if "raise" in s["legal"]: return {"action":"raise","amount":min(s["max_raise"],max(s["min_raise"],s["pot"]))}
        return {"action":"call"} if "call" in s["legal"] else {"action":"check"}
