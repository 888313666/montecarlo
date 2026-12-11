"""Monte Carlo Cup bot: range-weighted Monte Carlo equity, tight-aggressive value play,
Bayesian opponent-pick model for the Bazaar market (round 1), high/low call for Seesaw (round 2)."""

import random
import time

try:
    from phevaluator import evaluate_cards as _EV
except Exception:  # pragma: no cover
    _EV = None

RANKS = "23456789TJQKA"
SUITS = "cdhs"

P = dict(
    floor_base=0.12, floor_thr=0.35, floor_slope=0.8,
    pf_open=0.40, pf_open_big=0.50, pf_limp=0.36, pf_3bet=0.58, pf_shove_big=0.52,
    pf_cm_small=0.04, pf_cm_big=0.02, bb_raise=0.52, bb_raise_mix=0.56,
    raise_e=0.75, allin_e=0.90, cm_flop=0.05, cm_turn=0.04, cm_river=0.02,
    bet_big=0.80, bet_val=0.52, size_big=0.75, size_val=0.6,
    bluff_e=0.35, bluff_fr=0.38, bluff_p=0.35, bluff_size=0.5,
    stab_p=0.8, stab_lo=0.0, stab_size=0.5, stab_streets=1,
)

# ---- Round 2 "Seesaw": at the river both players say "high" or "low".
# Same calls: high = better hand wins, low = worse hand wins. Different calls: split, every
# chip goes back to its owner, so the hand scores 0.
# Prior share of "low" calls by the opponent: many bots will not implement seesaw (always
# "high"); the rule's example says low with the weaker half of hands (about 50 % low).
SEESAW_LOW_PRIOR = 0.25
SEESAW_PRIOR_N = 4.0       # prior weight in hands: a half has only 20-50 hands
SEESAW_SAMPLE = 300        # opponent hands sampled in seesaw(): ~2 ms, enough for a 2-way choice
# Free-roll exploit. Against a bot that always says "high" (no seesaw method), every showdown
# is worth max(0, result) to us: when behind we say "low" and the split returns all chips.
# Then shoving before the river cannot lose. We switch it on only after proof: the opponent
# said "high" with a hand in the weakest WEAK_PCT of hands at least WEAK_HIGH_NEEDED times
# and never said "low". One "low" switches it off for the rest of the half.
WEAK_PCT = 0.35            # the example bot says high only above the 50th percentile
WEAK_HIGH_NEEDED = 2       # two weak "high" calls: a strength-based caller would not make them

PF_TABLE = {'22': 0.495, '32s': 0.363, '32o': 0.314, '42s': 0.361, '42o': 0.336, '52s': 0.385, '52o': 0.342, '62s': 0.383, '62o': 0.34, '72s': 0.389, '72o': 0.349, '82s': 0.408, '82o': 0.367, '92s': 0.436, '92o': 0.399, 'T2s': 0.459, 'T2o': 0.42, 'J2s': 0.472, 'J2o': 0.447, 'Q2s': 0.506, 'Q2o': 0.467, 'K2s': 0.532, 'K2o': 0.498, 'A2s': 0.574, 'A2o': 0.559, '33': 0.536, '43s': 0.372, '43o': 0.354, '53s': 0.386, '53o': 0.365, '63s': 0.394, '63o': 0.366, '73s': 0.401, '73o': 0.367, '83s': 0.404, '83o': 0.366, '93s': 0.431, '93o': 0.386, 'T3s': 0.453, 'T3o': 0.416, 'J3s': 0.479, 'J3o': 0.448, 'Q3s': 0.509, 'Q3o': 0.476, 'K3s': 0.54, 'K3o': 0.519, 'A3s': 0.578, 'A3o': 0.546, '44': 0.571, '54s': 0.409, '54o': 0.384, '64s': 0.416, '64o': 0.387, '74s': 0.421, '74o': 0.392, '84s': 0.422, '84o': 0.4, '94s': 0.437, '94o': 0.411, 'T4s': 0.459, 'T4o': 0.443, 'J4s': 0.488, 'J4o': 0.458, 'Q4s': 0.52, 'Q4o': 0.491, 'K4s': 0.545, 'K4o': 0.516, 'A4s': 0.586, 'A4o': 0.575, '55': 0.606, '65s': 0.439, '65o': 0.398, '75s': 0.444, '75o': 0.394, '85s': 0.44, '85o': 0.404, '95s': 0.461, '95o': 0.435, 'T5s': 0.475, 'T5o': 0.444, 'J5s': 0.502, 'J5o': 0.476, 'Q5s': 0.522, 'Q5o': 0.505, 'K5s': 0.559, 'K5o': 0.534, 'A5s': 0.607, 'A5o': 0.561, '66': 0.628, '76s': 0.45, '76o': 0.426, '86s': 0.452, '86o': 0.432, '96s': 0.48, '96o': 0.461, 'T6s': 0.494, 'T6o': 0.456, 'J6s': 0.512, 'J6o': 0.486, 'Q6s': 0.526, 'Q6o': 0.514, 'K6s': 0.572, 'K6o': 0.528, 'A6s': 0.597, 'A6o': 0.588, '77': 0.664, '87s': 0.477, '87o': 0.458, '97s': 0.494, '97o': 0.456, 'T7s': 0.502, 'T7o': 0.473, 'J7s': 0.516, 'J7o': 0.505, 'Q7s': 0.538, 'Q7o': 0.522, 'K7s': 0.581, 'K7o': 0.561, 'A7s': 0.608, 'A7o': 0.586, '88': 0.692, '98s': 0.504, '98o': 0.485, 'T8s': 0.522, 'T8o': 0.511, 'J8s': 0.545, 'J8o': 0.514, 'Q8s': 0.569, 'Q8o': 0.528, 'K8s': 0.586, 'K8o': 0.556, 'A8s': 0.63, 'A8o': 0.595, '99': 0.717, 'T9s': 0.534, 'T9o': 0.526, 'J9s': 0.56, 'J9o': 0.534, 'Q9s': 0.571, 'Q9o': 0.542, 'K9s': 0.6, 'K9o': 0.568, 'A9s': 0.63, 'A9o': 0.613, 'TT': 0.747, 'JTs': 0.561, 'JTo': 0.555, 'QTs': 0.593, 'QTo': 0.575, 'KTs': 0.619, 'KTo': 0.593, 'ATs': 0.639, 'ATo': 0.622, 'JJ': 0.767, 'QJs': 0.606, 'QJo': 0.575, 'KJs': 0.63, 'KJo': 0.609, 'AJs': 0.659, 'AJo': 0.633, 'QQ': 0.794, 'KQs': 0.63, 'KQo': 0.614, 'AQs': 0.661, 'AQo': 0.65, 'KK': 0.827, 'AKs': 0.674, 'AKo': 0.647, 'AA': 0.855}


def cid(c):
    return RANKS.index(c[0]) * 4 + SUITS.index(c[1])


def pf_key(a, b):
    ra, rb = a // 4, b // 4
    if ra < rb:
        ra, rb = rb, ra
    if ra == rb:
        return RANKS[ra] + RANKS[rb]
    return RANKS[ra] + RANKS[rb] + ("s" if a % 4 == b % 4 else "o")


def pf_strength(a, b):
    return PF_TABLE.get(pf_key(a, b), 0.5)


class Bot:
    def __init__(self):
        self.rng = random.Random(12345)
        self.n_total = None
        self.clock = 800.0
        self.hand_no = 0
        # opponent pick model (Bayesian model averaging)
        self.pick_counts = [0, 0, 0]
        self.src_ll = [0.0, 0.0, 0.0]  # strength-model, index-freq, uniform
        self.last_pick_model = None
        self.last_market = None
        # opponent tendencies
        self.opp_actions = 0
        self.opp_raises = 0
        self.my_bets = 0
        self.opp_folds_to_bet = 0
        self.cur = None
        self.last_bet_hand = -1
        # seesaw: opponent's calls so far, and this hand's history from our own act() calls
        # (seesaw() gets no history)
        self.opp_side_n = 0
        self.opp_side_low = 0
        self.opp_weak_high = 0     # times the opponent said "high" with a weak hand (seen at showdown)
        self.hand_hist = (None, [], False)

    # ------------------------------------------------------------------ time
    def budget(self, hand):
        """seconds allowed for this decision"""
        clock = self.clock
        n = self.n_total or 50
        left = max(1, n - hand)
        ms = 0.22 * clock / (left * 4.0 + 2)
        ms = max(0.6, min(ms, 20.0))
        if clock < 120:
            ms = 0.4
        return ms / 1000.0

    # ------------------------------------------------------------------ hooks
    def on_match_start(self, info):
        pass

    def on_hand_start(self, hand):
        self.cur = None

    def on_hand_end(self, result):
        try:
            mp = result.get("my_pick")
            op = result.get("opp_pick")
            if op is not None and isinstance(op, int) and 0 <= op <= 2:
                model = self.last_pick_model
                preds = self._pick_sources(model)
                for s in range(3):
                    p = max(1e-4, preds[s][op])
                    import math
                    self.src_ll[s] += math.log(p)
                self.pick_counts[op] += 1
            if result.get("opp_side") in ("high", "low"):
                self.opp_side_n += 1
                if result.get("opp_side") == "low":
                    self.opp_side_low += 1
                oh, bd = result.get("opp_hole"), result.get("board")
                if result.get("opp_side") == "high" and oh and bd and len(bd) == 5:
                    if self._hand_pct([cid(c) for c in oh], [cid(c) for c in bd]) < WEAK_PCT:
                        self.opp_weak_high += 1
            if self.last_bet_hand == result.get("hand", -1) and not result.get("showdown") and (result.get("delta") or 0) > 0:
                self.opp_folds_to_bet += 1
        except Exception:
            pass

    # ------------------------------------------------------------------ seesaw
    def _opp_high_probs(self, cands, board):
        """P(opponent says "high") for each candidate hand on the full board.
        Model: with probability `always` the opponent always says high (no seesaw method);
        otherwise it says high with the stronger half of hands (the rule's example), softened
        between the 40th and 60th percentile because its own read of strength is noisy."""
        f = (self.opp_side_low + SEESAW_LOW_PRIOR * SEESAW_PRIOR_N) / (self.opp_side_n + SEESAW_PRIOR_N)
        always = min(1.0, max(0.0, 1.0 - 2.0 * f))   # example-style bots say low ~50 % of the time
        if self._free_roll():
            always = 1.0
        n = len(cands)
        vals = [_EV(h[0], h[1], *board) for h in cands]
        order = sorted(range(n), key=lambda i: -vals[i])   # weakest first (higher score = worse)
        probs = [0.0] * n
        for r, i in enumerate(order):
            pct = (r + 0.5) / n
            strong = min(1.0, max(0.0, (pct - 0.4) / 0.2))
            probs[i] = always + (1.0 - always) * strong
        return probs, vals

    def _hand_pct(self, hole, board):
        """Share of random opponent hands that this hand beats on the full board (ties half)."""
        unk = [c for c in range(52) if c not in set(hole) | set(board)]
        me = _EV(hole[0], hole[1], *board)
        rng = self.rng
        tot = 0.0
        for _ in range(200):
            a, b = rng.sample(unk, 2)
            o = _EV(a, b, *board)
            tot += 1.0 if me < o else (0.5 if me == o else 0.0)
        return tot / 200.0

    def _free_roll(self):
        """True once the opponent is shown to say "high" regardless of its cards."""
        return self.opp_side_low == 0 and self.opp_weak_high >= WEAK_HIGH_NEEDED

    def seesaw(self, state):
        try:
            return self._seesaw(state)
        except Exception:
            return "high"

    def _seesaw(self, state):
        """Say the side with the higher expected showdown result against the opponent's range
        (betting history weights x its chance of saying each side). Payoff per showdown:
        +1 win, -1 loss, 0 tie; different calls give 0."""
        t0 = time.perf_counter()
        hole = [cid(c) for c in state["hole"]]
        board = [cid(c) for c in state["board"]]
        hand, history, button = self.hand_hist
        if hand != state.get("hand"):
            history, button = [], bool(state.get("button"))
        unk = [c for c in range(52) if c not in set(hole) | set(board)]
        rng = self.rng
        cands = set()
        while len(cands) < SEESAW_SAMPLE:
            a, b = rng.sample(unk, 2)
            cands.add((a, b) if a < b else (b, a))
        cands = list(cands)
        w = self._weights(cands, history, board, button)
        ph, vals = self._opp_high_probs(cands, board)
        me = _EV(hole[0], hole[1], *board)
        ev_high = ev_low = 0.0
        for i in range(len(cands)):
            s = 1.0 if me < vals[i] else (-1.0 if me > vals[i] else 0.0)
            ev_high += w[i] * ph[i] * s
            ev_low -= w[i] * (1.0 - ph[i]) * s
        self._spend(t0)
        return "high" if ev_high >= ev_low else "low"

    # ------------------------------------------------------------------ pick
    def _pick_sources(self, model):
        if model is None:
            model = [1 / 3.0] * 3
        a = [0.88 * m + 0.04 for m in model]
        n = sum(self.pick_counts)
        b = [(c + 1.0) / (n + 3.0) for c in self.pick_counts]
        c = [1 / 3.0] * 3
        return [a, b, c]

    def pick(self, state):
        t0 = time.perf_counter()
        try:
            return self._pick(state, t0)
        except Exception:
            return 0

    def _pick(self, state, t0):
        mine = cid(state["hole"][0])
        market = [cid(c) for c in state["market"]]
        hand = state.get("hand", self.hand_no)
        self.hand_no = hand
        known = set([mine] + market)
        unk = [c for c in range(52) if c not in known]
        # model of opponent pick: maximise preflop strength with a random private card
        cnt = [0.0, 0.0, 0.0]
        for u in unk:
            vals = [pf_strength(u, m) for m in market]
            best = max(vals)
            ws = [i for i in range(3) if vals[i] >= best - 1e-9]
            for i in ws:
                cnt[i] += 1.0 / len(ws)
        tot = sum(cnt)
        model = [x / tot for x in cnt]
        self.last_pick_model = model
        preds = self._pick_sources(model)
        mx = max(self.src_ll)
        import math
        prior = [0.5, 0.3, 0.2]
        ws = [prior[s] * math.exp(self.src_ll[s] - mx) for s in range(3)]
        sw = sum(ws)
        P = [sum(ws[s] * preds[s][j] for s in range(3)) / sw for j in range(3)]

        # equities
        bud = min(0.008, self.budget(hand) * 1.5)
        deadline = t0 + bud
        rng = self.rng
        ev = _EV
        E = [[0.0] * 3 for _ in range(3)]
        sims = 0
        acc = {}
        for i in range(3):
            for j in range(3):
                if i != j:
                    acc[(i, j)] = [0.0, 0]
        acc_clash = [0.0, 0]
        pairs = list(acc.keys())
        while True:
            for (i, j) in pairs:
                s = rng.sample(unk, 6)
                my = (mine, market[i])
                b = s[1:]
                m = ev(mine, market[i], *b)
                o = ev(s[0], market[j], *b)
                a = acc[(i, j)]
                a[0] += 1.0 if m < o else (0.5 if m == o else 0.0)
                a[1] += 1
            s = rng.sample(unk, 8)
            b = s[3:]
            m = ev(mine, s[0], *b)
            o = ev(s[1], s[2], *b)
            acc_clash[0] += 1.0 if m < o else (0.5 if m == o else 0.0)
            acc_clash[1] += 1
            sims += 1
            if sims >= 40 and (sims % 10 == 0) and time.perf_counter() > deadline:
                break
            if sims >= 600:
                break
        clash_eq = acc_clash[0] / acc_clash[1]
        best_i, best_v = 0, -1.0
        for i in range(3):
            v = 0.0
            for j in range(3):
                if i == j:
                    v += P[j] * clash_eq
                else:
                    a = acc[(i, j)]
                    v += P[j] * a[0] / a[1]
            if v > best_v:
                best_v, best_i = v, i
        self._spend(t0)
        return int(best_i)

    def _spend(self, t0):
        self.clock -= (time.perf_counter() - t0) * 1000.0 + 0.5

    # ------------------------------------------------------------------ act
    def act(self, state):
        t0 = time.perf_counter()
        try:
            a = self._act(state, t0)
            a = self._legalize(a, state)
        except Exception as e:  # never fault
            try:
                print("err", repr(e))
            except Exception:
                pass
            legal = state.get("legal", [])
            a = {"action": "check"} if "check" in legal else {"action": "fold"}
        self._spend(t0)
        return a

    def _legalize(self, a, state):
        legal = state["legal"]
        act = a.get("action")
        if act == "raise":
            if "raise" not in legal:
                return {"action": "call"} if "call" in legal else {"action": "check"}
            lo, hi = int(state["min_raise"]), int(state["max_raise"])
            amt = int(a.get("amount", lo))
            amt = max(lo, min(hi, amt))
            # avoid leaving a tiny behind stack
            if hi - amt < 0.3 * amt:
                amt = hi
            return {"action": "raise", "amount": amt}
        if act == "fold" and "check" in legal:
            return {"action": "check"}
        if act == "check" and "check" not in legal:
            return {"action": "fold"}
        if act == "call" and "call" not in legal:
            return {"action": "check"}
        if act not in legal:
            return {"action": "check"} if "check" in legal else {"action": "fold"}
        return a

    # opponent candidate hands --------------------------------------------
    def _candidates(self, state, my, board, dead_known):
        """returns list of opponent hands (tuples) and whether known card exists"""
        known_opp = None
        market = state.get("market") or []
        clash = state.get("clash")
        op = state.get("opp_pick")
        if market and clash is False and isinstance(op, int) and 0 <= op < len(market):
            known_opp = cid(market[op])
        excl = set(my) | set(board) | dead_known
        if known_opp is not None:
            excl.add(known_opp)
            unk = [c for c in range(52) if c not in excl]
            return [(known_opp, u) for u in unk], unk, known_opp
        unk = [c for c in range(52) if c not in excl]
        rng = self.rng
        cands = set()
        tries = 0
        while len(cands) < 160 and tries < 600:
            a, b = rng.sample(unk, 2)
            if a > b:
                a, b = b, a
            cands.add((a, b))
            tries += 1
        return list(cands), unk, None

    def _weights(self, cands, history, board, button):
        n = len(cands)
        w = [1.0] * n
        ev = _EV
        # opponent tendencies flatten the weighting for maniacs
        aggr = (self.opp_raises + 2.0) / (self.opp_actions + 6.0)
        floor = P["floor_base"] + max(0.0, aggr - P["floor_thr"]) * P["floor_slope"]
        floor = min(floor, 0.5)
        # reconstruct street contributions
        streets = ["preflop", "flop", "turn", "river"]
        nb = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}
        pct_cache = {}

        def pct(street):
            if street in pct_cache:
                return pct_cache[street]
            k = nb[street]
            if k == 0:
                vals = [pf_strength(h[0], h[1]) for h in cands]
                # higher better
                order = sorted(range(n), key=lambda i: vals[i])
            else:
                bd = board[:k]
                if len(bd) < k:
                    pct_cache[street] = None
                    return None
                vals = [ev(h[0], h[1], *bd) for h in cands]
                order = sorted(range(n), key=lambda i: -vals[i])
            p = [0.0] * n
            for r, i in enumerate(order):
                p[i] = (r + 0.5) / n
            pct_cache[street] = p
            return p

        pot = 3.0
        my_sb = 1.0 if button else 2.0
        op_sb = 2.0 if button else 1.0
        cur_street = "preflop"
        for h in history:
            try:
                st, who, act, amt = h[0], h[1], h[2], (h[3] if len(h) > 3 else 0)
            except Exception:
                continue
            if st != cur_street:
                cur_street = st
                my_sb = 0.0
                op_sb = 0.0
            amt = amt or 0
            if who == "me":
                if act == "raise":
                    pot += amt - my_sb
                    my_sb = float(amt)
                elif act == "call":
                    pot += op_sb - my_sb
                    my_sb = op_sb
                continue
            if who != "opp":
                continue
            p = pct(st)
            if act == "raise":
                add = amt - op_sb
                r = add / max(pot, 1.0)
                pot += add
                op_sb = float(amt)
                k = 1.0 + min(2.0, r)
                if p is not None:
                    for i in range(n):
                        w[i] *= floor + (1 - floor) * (p[i] ** k)
            elif act == "call":
                pot += my_sb - op_sb
                op_sb = my_sb
                if p is not None:
                    if st == "preflop" and my_sb <= 2:
                        # limp: mildly capped
                        for i in range(n):
                            w[i] *= 1.0 - 0.35 * p[i] ** 3
                    else:
                        for i in range(n):
                            w[i] *= 0.25 + 0.75 * (p[i] ** 0.6)
            elif act == "check":
                if p is not None:
                    for i in range(n):
                        w[i] *= 1.0 - 0.3 * p[i] ** 3
        return w

    def _equity(self, my, board, cands, w, unk, deadline, maxs=3000):
        ev = _EV
        rng = self.rng
        need = 5 - len(board)
        n = len(cands)
        tw = sum(w)
        if tw <= 0:
            w = [1.0] * n
            tw = float(n)
        if need == 0:
            m = ev(my[0], my[1], *board)
            e = 0.0
            for i in range(n):
                h = cands[i]
                o = ev(h[0], h[1], *board)
                e += w[i] * (1.0 if m < o else (0.5 if m == o else 0.0))
            return e / tw
        cw = []
        acc = 0.0
        for x in w:
            acc += x
            cw.append(acc)
        tot = 0.0
        cnt = 0
        b = list(board)
        while cnt < maxs:
            idxs = rng.choices(range(n), cum_weights=cw, k=50)
            for i in idxs:
                h = cands[i]
                s = rng.sample(unk, need + 2)
                run = [c for c in s if c != h[0] and c != h[1]][:need]
                bb = b + run
                m = ev(my[0], my[1], *bb)
                o = ev(h[0], h[1], *bb)
                tot += 1.0 if m < o else (0.5 if m == o else 0.0)
            cnt += 50
            if time.perf_counter() > deadline:
                break
        return tot / cnt

    def _act(self, state, t0):
        legal = state["legal"]
        hand = state.get("hand", 0)
        clk = state.get("clock_ms")
        if clk is not None:
            self.clock = float(clk)
            if self.n_total is None:
                # Half length from the bank (500 ms + 15 ms per deal). At least 20 deals (a lap
                # half) in case the platform grows the bank per deal instead of giving it up front.
                self.n_total = max(20, int(round((clk - 500.0) / 15.0)) + hand)
        if self.cur != hand:
            self.cur = hand
        hole = [cid(c) for c in state["hole"]]
        board = [cid(c) for c in state["board"]]
        market = state.get("market") or []
        dead = set()
        for c in market:
            x = cid(c)
            if x not in hole:
                dead.add(x)
        history = state.get("history") or []
        button = bool(state.get("button"))
        self.hand_hist = (hand, history, button)
        my_side, opp_side = state.get("my_side"), state.get("opp_side")
        if my_side in ("high", "low") and opp_side in ("high", "low") and my_side != opp_side:
            # Different calls: any showdown is a split that returns every chip, so betting
            # costs nothing and a fold by the opponent wins the pot. Shove, or call.
            if "raise" in legal:
                return {"action": "raise", "amount": int(state["max_raise"])}
            return {"action": "call"} if "call" in legal else {"action": "check"}
        if self._free_roll() and len(board) < 5:
            # Before the river against an always-"high" opponent: any showdown is a free roll,
            # so put all chips in (a fold by them wins the pot, a call can only gain).
            if "raise" in legal:
                return {"action": "raise", "amount": int(state["max_raise"])}
            return {"action": "call"} if "call" in legal else {"action": "check"}
        # opponent stats from this decision's history (count once per action)
        self._track(history, hand)

        cands, unk_all, known = self._candidates(state, hole, board, dead)
        w = self._weights(cands, history, board, button)
        low = False
        if my_side in ("high", "low") and my_side == opp_side and len(board) == 5:
            # Same calls: the opponent's call tells us about its hand; weight its range by
            # the chance it says what it said.
            ph, _ = self._opp_high_probs(cands, board)
            if opp_side == "high":
                w = [w[i] * ph[i] for i in range(len(w))]
            else:
                w = [w[i] * (1.0 - ph[i]) for i in range(len(w))]
            low = my_side == "low"
        bud = self.budget(hand)
        deadline = t0 + bud
        unk = [c for c in range(52) if c not in set(hole) | set(board) | dead]
        if known is not None:
            unk = [c for c in unk if c != known]
            # unk then excludes known; candidates' other card removed per sim
        e = self._equity(hole, board, cands, w, unk, deadline)
        if low:
            e = 1.0 - e   # both said low: the worse hand wins, so our equity flips
        a = self._decide(e, state, hole, board, button)
        if board and a.get("action") == "raise":
            self.my_bets += 1
            self.last_bet_hand = hand
        else:
            self.last_bet_hand = -1
        return a

    def _track(self, history, hand):
        key = (hand, len(history))
        seen = getattr(self, "_seen", None)
        if seen is None or seen[0] != hand:
            self._seen = [hand, 0]
            seen = self._seen
        for h in history[seen[1]:]:
            try:
                if h[1] == "opp":
                    if h[2] in ("raise", "call", "check", "fold"):
                        self.opp_actions += 1
                    if h[2] == "raise":
                        self.opp_raises += 1
            except Exception:
                pass
        seen[1] = len(history)

    def _decide(self, e, state, hole, board, button):
        legal = state["legal"]
        pot = float(state["pot"])
        to_call = float(state.get("to_call", 0))
        my_stack = float(state.get("my_stack", 0))
        opp_stack = float(state.get("opp_stack", 0))
        my_sb = float(state.get("my_street_bet", 0))
        opp_sb = float(state.get("opp_street_bet", 0))
        can_raise = "raise" in legal
        rng = self.rng
        eff = min(my_stack, opp_stack + to_call)

        def raise_to(total):
            return {"action": "raise", "amount": int(round(total))}

        allin = {"action": "raise", "amount": int(state.get("max_raise", 0))} if can_raise else {"action": "call"}

        if not board:
            # ---------------- preflop
            if to_call > 0:
                odds = to_call / (pot + to_call)
                if opp_sb <= 2 and button:
                    if e > P["pf_open_big"] and can_raise:
                        return raise_to(6)
                    if e > P["pf_open"] and can_raise:
                        return raise_to(5)
                    if e > P["pf_limp"]:
                        return {"action": "call"}
                    return {"action": "fold"}
                if can_raise and e > P["pf_3bet"]:
                    if opp_sb >= 12 or my_stack + my_sb <= 40:
                        return allin
                    return raise_to(opp_sb * 3)
                if can_raise and e > P["pf_shove_big"] and opp_sb >= 10:
                    return allin
                margin = P["pf_cm_small"] if to_call < 20 else P["pf_cm_big"]
                if e > odds + margin:
                    return {"action": "call"}
                return {"action": "fold"}
            else:
                if can_raise and e > P["bb_raise"]:
                    return raise_to(8)
                if can_raise and e > P["bb_raise_mix"] and rng.random() < 0.5:
                    return raise_to(6)
                return {"action": "check"}

        # ---------------- postflop
        nbd = len(board)
        river = nbd == 5
        if to_call > 0:
            odds = to_call / (pot + to_call)
            margin = P["cm_river"] if river else (P["cm_flop"] if nbd == 3 else P["cm_turn"])
            if can_raise and e > P["raise_e"]:
                if eff <= pot * 1.5 or e > P["allin_e"]:
                    return allin
                return raise_to(opp_sb + (pot + to_call) * 1.0)
            if e > odds + margin:
                return {"action": "call"}
            return {"action": "fold"}
        if can_raise:
            if e > P["bet_big"]:
                if eff <= pot * 1.3:
                    return allin
                return raise_to(max(2, pot * P["size_big"]))
            if e > P["bet_val"]:
                if eff <= pot * 0.8:
                    return allin
                return raise_to(max(2, pot * P["size_val"]))
            # stab / semi-bluff
            if P["stab_p"] > 0 and e > P["stab_lo"] and (nbd - 2) <= P["stab_streets"] and rng.random() < P["stab_p"]:
                return raise_to(max(2, pot * P["stab_size"]))
            fold_rate = (self.opp_folds_to_bet + 1.0) / (self.my_bets + 4.0)
            if e < P["bluff_e"] and fold_rate > P["bluff_fr"] and rng.random() < P["bluff_p"]:
                return raise_to(max(2, pot * P["bluff_size"]))
        return {"action": "check"}
