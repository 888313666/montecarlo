"""live: team live bot at the end of round 2 (prod2 + decl_unif=0, ss_cm=-0.05), pasted 11 Dec ~20:28. pick() code of round 1 omitted
(never called in seesaw); everything else verbatim."""

import bisect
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
    use_ss=1, ss_k=1.6, ss_cm=0.0, decl_unif=1.0, river_unif=0.5, pol_prior_w=0.3, pol_prior_n=4.0,
)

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


MIRROR_SAMPLE = 120   # our-range hands used to predict the opponent's call (~1 ms)


class Bot:
    def __init__(self):
        self.rng = random.Random(12345)
        self.n_total = None
        self.clock = 800.0
        self.hand_no = 0
        self.opp_actions = 0
        self.opp_raises = 0
        self.my_bets = 0
        self.opp_folds_to_bet = 0
        self.cur = None
        self.last_bet_hand = -1
        self.pol_weak = 0.0
        self.pol_strong = 0.0
        self.side_n = 0
        self.side_low = 0
        self._hist = []
        self._hist_hand = -1
        self._rv = None

    def budget(self, hand):
        clock = self.clock
        n = self.n_total or 50
        left = max(1, n - hand)
        ms = 0.06 * clock / (left * 4.0 + 2)
        ms = max(0.3, min(ms, 4.0))
        if clock < 200:
            ms = 0.2
        return ms / 1000.0

    def _low_clock(self, hand):
        n = self.n_total or 50
        left = max(1, n - hand)
        return self.clock < 250 or self.clock / left < 18

    def on_match_start(self, info):
        pass

    def on_hand_start(self, hand):
        self.cur = None
        self._hist = []
        self._rv = None

    def seesaw(self, state):
        t0 = time.perf_counter()
        try:
            side = self._seesaw(state)
        except Exception as e:
            try:
                print("seesaw err", repr(e))
            except Exception:
                pass
            side = "high"
        self._spend(t0)
        return side if side in ("high", "low") else "high"

    def _river_data(self, hand, hole, board, history, button):
        rv = getattr(self, "_rv", None)
        if rv is None or rv["hand"] != hand:
            excl = set(hole) | set(board)
            unk = [c for c in range(52) if c not in excl]
            cands = [(unk[i], unk[j]) for i in range(len(unk)) for j in range(i + 1, len(unk))]
            left = max(1, (self.n_total or 50) - hand)
            per_hand = self.clock / left
            k = 220
            if per_hand < 20 or self.clock < 200:
                k = 60 if (per_hand < 10 or self.clock < 100) else 120
            cands = self.rng.sample(cands, min(k, len(cands)))
            ev = _EV
            o = [ev(h[0], h[1], *board) for h in cands]
            so = sorted(o)
            n = len(so)
            y = [(n - bisect.bisect_right(so, r) + 0.5 * (bisect.bisect_right(so, r) - bisect.bisect_left(so, r))) / n
                 for r in o]
            rv = {"hand": hand, "cands": cands, "m": ev(hole[0], hole[1], *board), "o": o, "y": y, "pct": {}}
            self._rv = rv
        w = self._weights(rv["cands"], history, board, button, pct_cache=rv["pct"])
        return rv, w

    def _seesaw(self, state):
        try:
            side = self._seesaw_mirror(state)
            if side in ("high", "low"):
                return side
        except Exception:
            pass
        return self._seesaw_plain(state)

    def _seesaw_mirror(self, state):
        """Predict the opponent's call with its own rule (high iff it beats more of OUR range, as read
        from our betting, than it loses to), then say the side with the higher expected showdown."""
        hole = [cid(c) for c in state["hole"]]
        board = [cid(c) for c in state["board"]]
        hand = state.get("hand", 0)
        hist = self._hist if getattr(self, "_hist_hand", None) == hand else []
        button = bool(state.get("button"))
        rv, w = self._river_data(hand, hole, board, hist, button)
        m, o = rv["m"], rv["o"]
        # our range as the opponent sees it: same history with the seats swapped
        swapped = [[h[0], "opp" if h[1] == "me" else "me", h[2], h[3] if len(h) > 3 else 0] for h in hist]
        unk = [c for c in range(52) if c not in set(board)]
        us = set()
        while len(us) < MIRROR_SAMPLE:
            a, b = self.rng.sample(unk, 2)
            us.add((a, b) if a < b else (b, a))
        us = list(us)
        wu = self._weights(us, swapped, board, not button)
        su = sorted(zip([_EV(h[0], h[1], *board) for h in us], wu))
        scores = [x[0] for x in su]
        cum = [0.0]
        for x in su:
            cum.append(cum[-1] + x[1])
        total = cum[-1] or 1.0
        tw = sum(w) or 1.0
        nn = float(len(w)) or 1.0
        ev_high = ev_low = 0.0
        for i in range(len(o)):
            lo = bisect.bisect_left(scores, o[i])
            hi = bisect.bisect_right(scores, o[i])
            beats = total - cum[hi]        # our hands with a higher (worse) score
            loses = cum[lo]
            opp_high = beats >= loses
            s = 1.0 if m < o[i] else (-1.0 if m > o[i] else 0.0)
            wi = 0.5 * w[i] / tw + 0.5 / nn   # half range, half uniform: robust to a misread range
            if opp_high:
                ev_high += wi * s
            else:
                ev_low -= wi * s
        return "high" if ev_high >= ev_low else "low"

    def _seesaw_plain(self, state):
        hole = [cid(c) for c in state["hole"]]
        board = [cid(c) for c in state["board"]]
        hand = state.get("hand", 0)
        hist = self._hist if getattr(self, "_hist_hand", None) == hand else []
        rv, w = self._river_data(hand, hole, board, hist, bool(state.get("button")))
        m, o = rv["m"], rv["o"]
        win = lose = tw = 0.0
        uw = ul = 0
        for i in range(len(o)):
            tw += w[i]
            if m < o[i]:
                win += w[i]
                uw += 1
            elif m > o[i]:
                lose += w[i]
                ul += 1
        n = max(1, len(o))
        a = P["decl_unif"]
        tw = tw if tw > 0 else 1.0
        d = (1 - a) * (win - lose) / tw + a * (uw - ul) / n
        return "high" if d >= 0 else "low"

    def _polar(self):
        return (self.pol_weak + P["pol_prior_w"] * P["pol_prior_n"]) / (self.pol_weak + self.pol_strong + P["pol_prior_n"])

    def _learn_polar(self, result):
        oh = result.get("opp_hole")
        if not result.get("showdown") or not oh or len(oh) != 2:
            return
        hist = self._hist if self._hist_hand == result.get("hand") else []
        if not any(h[1] == "opp" and h[2] == "raise" and h[0] != "preflop" for h in hist):
            return
        board = [cid(c) for c in result.get("board") or []]
        if len(board) != 5:
            return
        o = [cid(c) for c in oh]
        excl = set(o) | set(board)
        unk = [c for c in range(52) if c not in excl]
        ev = _EV
        r = ev(o[0], o[1], *board)
        beat = 0.0
        k = 0
        for _ in range(80):
            a, b = self.rng.sample(unk, 2)
            x = ev(a, b, *board)
            beat += 1.0 if r < x else (0.5 if r == x else 0.0)
            k += 1
        y = beat / k
        if y < 0.45:
            self.pol_weak += 1
        elif y > 0.55:
            self.pol_strong += 1

    def _side_prob(self, side, y):
        n = self.side_n
        if self.side_low == 0 and side == "high":
            return 1.0
        p_hi = 0.92 if y > 0.5 else 0.08
        if self.side_low == 0 and n >= 3:
            p_hi = 0.97 if y > 0.5 else 0.5
        return p_hi if side == "high" else 1.0 - p_hi

    def _river_act(self, state, t0):
        legal = state["legal"]
        my_side, opp_side = state.get("my_side"), state.get("opp_side")
        if my_side != opp_side:
            if "raise" in legal:
                return {"action": "raise", "amount": int(state["max_raise"])}
            return {"action": "call"} if "call" in legal else {"action": "check"}
        hole = [cid(c) for c in state["hole"]]
        board = [cid(c) for c in state["board"]]
        hand = state.get("hand", 0)
        rv, w = self._river_data(hand, hole, board, state.get("history") or [], bool(state.get("button")))
        m, o, y = rv["m"], rv["o"], rv["y"]
        low = my_side == "low"
        tot = win = 0.0
        tw0 = sum(w) or 1.0
        nn = float(len(w)) or 1.0
        bu = P["river_unif"]
        for i in range(len(o)):
            wi = ((1 - bu) * w[i] / tw0 + bu / nn) * self._side_prob(opp_side, y[i])
            if wi <= 0:
                continue
            tot += wi
            if m == o[i]:
                win += 0.5 * wi
            elif (m < o[i]) != low:
                win += wi
        e = win / tot if tot > 0 else 0.5
        a = self._decide(e, state, hole, board, bool(state.get("button")))
        if a.get("action") == "raise":
            self.my_bets += 1
            self.last_bet_hand = hand
        else:
            self.last_bet_hand = -1
        return a

    def on_hand_end(self, result):
        try:
            if self.last_bet_hand == result.get("hand", -1) and not result.get("showdown") and (result.get("delta") or 0) > 0:
                self.opp_folds_to_bet += 1
            self._learn_polar(result)
            os_ = result.get("opp_side")
            if os_ in ("high", "low"):
                self.side_n += 1
                if os_ == "low":
                    self.side_low += 1
        except Exception:
            pass

    def _spend(self, t0):
        self.clock -= (time.perf_counter() - t0) * 1000.0 + 0.5

    def act(self, state):
        t0 = time.perf_counter()
        try:
            a = self._act(state, t0)
            a = self._legalize(a, state)
        except Exception as e:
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

    def _candidates(self, state, my, board, dead_known):
        excl = set(my) | set(board) | dead_known
        unk = [c for c in range(52) if c not in excl]
        rng = self.rng
        cands = set()
        tries = 0
        ncand = 60 if self._low_clock(self.hand_no) else 110
        while len(cands) < ncand and tries < 600:
            a, b = rng.sample(unk, 2)
            if a > b:
                a, b = b, a
            cands.add((a, b))
            tries += 1
        return list(cands), unk, None

    def _weights(self, cands, history, board, button, pct_cache=None):
        n = len(cands)
        w = [1.0] * n
        ev = _EV
        aggr = (self.opp_raises + 2.0) / (self.opp_actions + 6.0)
        floor = P["floor_base"] + max(0.0, aggr - P["floor_thr"]) * P["floor_slope"]
        floor = min(floor, 0.5)
        pw = self._polar()
        nb = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}
        if pct_cache is None:
            pct_cache = {}

        def pct(street):
            if street in pct_cache:
                return pct_cache[street]
            k = nb[street]
            if k == 0:
                vals = [pf_strength(h[0], h[1]) for h in cands]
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
                    if st == "preflop":
                        for i in range(n):
                            w[i] *= floor + (1 - floor) * (p[i] ** k)
                    else:
                        ps = 1.0 - pw
                        for i in range(n):
                            q = p[i]
                            w[i] *= floor + (1 - floor) * (ps * q ** k + pw * (1.0 - q) ** k)
            elif act == "call":
                pot += my_sb - op_sb
                op_sb = my_sb
                if p is not None:
                    if st == "preflop" and my_sb <= 2:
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

    def _equity(self, my, board, cands, w, unk, deadline, maxs=1500):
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

    def _ss_equity(self, my, board, cands, w, unk, deadline, maxruns=40):
        ev = _EV
        rng = self.rng
        need = 5 - len(board)
        n = len(cands)
        always_high = self.side_low == 0 and self.side_n >= 4
        diff_val = 0.5
        tot = 0.0
        runs = 0
        b0 = list(board)
        while runs < maxruns:
            run = rng.sample(unk, need)
            rs = set(run)
            bb = b0 + run
            m = ev(my[0], my[1], *bb)
            os_ = []
            ws = []
            for i in range(n):
                h = cands[i]
                if h[0] in rs or h[1] in rs:
                    continue
                os_.append(ev(h[0], h[1], *bb))
                ws.append(w[i])
            k = len(os_)
            if k == 0:
                continue
            tw = sum(ws)
            if tw <= 0:
                ws = [1.0] * k
                tw = float(k)
            winw = losew = 0.0
            for j in range(k):
                if m < os_[j]:
                    winw += ws[j]
                elif m > os_[j]:
                    losew += ws[j]
            my_high = winw >= losew
            so = sorted(os_)
            acc = 0.0
            for j in range(k):
                r = os_[j]
                if always_high:
                    opp_high = True
                else:
                    lo = bisect.bisect_left(so, r)
                    hi = bisect.bisect_right(so, r)
                    opp_high = (k - hi) + 0.5 * (hi - lo) > 0.5 * k
                if opp_high != my_high:
                    acc += ws[j] * diff_val
                elif m == r:
                    acc += ws[j] * 0.5
                elif (m < r) == my_high:
                    acc += ws[j]
            tot += acc / tw
            runs += 1
            if runs >= 2 and time.perf_counter() > deadline:
                break
        return tot / runs if runs else 0.5

    def _act(self, state, t0):
        legal = state["legal"]
        hand = state.get("hand", 0)
        clk = state.get("clock_ms")
        if clk is not None:
            self.clock = float(clk)
            if self.n_total is None:
                self.n_total = max(5, int(round((clk - 500.0) / 15.0)) + hand)
        self.hand_no = hand
        if self.cur != hand:
            self.cur = hand
        self._hist = list(state.get("history") or [])
        self._hist_hand = hand
        if state.get("street") == "river" and state.get("my_side") in ("high", "low") \
                and state.get("opp_side") in ("high", "low"):
            return self._river_act(state, t0)
        hole = [cid(c) for c in state["hole"]]
        board = [cid(c) for c in state["board"]]
        dead = set()
        history = state.get("history") or []
        button = bool(state.get("button"))
        self._track(history, hand)
        cands, unk_all, known = self._candidates(state, hole, board, dead)
        w = self._weights(cands, history, board, button)
        bud = self.budget(hand)
        deadline = t0 + bud
        unk = [c for c in range(52) if c not in set(hole) | set(board) | dead]
        if board and len(board) < 5 and P["use_ss"] and not self._low_clock(hand):
            if len(cands) > 70:
                idx = self.rng.sample(range(len(cands)), 70)
                cands = [cands[i] for i in idx]
                w = [w[i] for i in idx]
            e = self._ss_equity(hole, board, cands, w, unk, deadline)
            a = self._decide(e, state, hole, board, button, share=True)
        else:
            e = self._equity(hole, board, cands, w, unk, deadline)
            a = self._decide(e, state, hole, board, button)
        if board and a.get("action") == "raise":
            self.my_bets += 1
            self.last_bet_hand = hand
        else:
            self.last_bet_hand = -1
        return a

    def _track(self, history, hand):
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

    def _decide(self, e, state, hole, board, button, share=False):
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

        nbd = len(board)
        river = nbd == 5
        e_call = e
        if share:
            e_call = e + P["ss_cm"]
            e = 0.5 + (e - 0.5) * P["ss_k"]
        if to_call > 0:
            odds = to_call / (pot + to_call)
            margin = P["cm_river"] if river else (P["cm_flop"] if nbd == 3 else P["cm_turn"])
            if share:
                margin = 0.0
            if can_raise and e > P["raise_e"]:
                if eff <= pot * 1.5 or e > P["allin_e"]:
                    return allin
                return raise_to(opp_sb + (pot + to_call) * 1.0)
            if e_call > odds + margin:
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
            if P["stab_p"] > 0 and e > P["stab_lo"] and (nbd - 2) <= P["stab_streets"] and rng.random() < P["stab_p"]:
                return raise_to(max(2, pot * P["stab_size"]))
            fold_rate = (self.opp_folds_to_bet + 1.0) / (self.my_bets + 4.0)
            if e < P["bluff_e"] and fold_rate > P["bluff_fr"] and rng.random() < P["bluff_p"]:
                return raise_to(max(2, pot * P["bluff_size"]))
        return {"action": "check"}

# round 2: calling wider before the river pays (a weak hand can still split at the river)
P.update(dict(cm_flop=-0.12, cm_turn=-0.12, cm_river=0.0, pf_cm_small=-0.04, pf_cm_big=-0.04))
P.update(dict(decl_unif=0.0, ss_cm=-0.05))
