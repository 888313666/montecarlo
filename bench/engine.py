"""Local heads-up NLHE engine in the platform's duplicate match format.

Variants (the round's extra rule):
    plain   the warm-up game: 2 private hole cards each, no extra fields in the state
    bazaar  round 1: 1 private card each + pick 1 of 3 open market cards
    seesaw  round 2: plain dealing; after the river card both say high/low (bot.seesaw)

To add a round's rule: add its name to VARIANTS, deal the hole cards for it in
deal_holes() and return the round's extra state fields from extra_fields().
"""
import random, time, importlib.util, sys
from phevaluator import evaluate_cards as ev

R = "23456789TJQKA"
VARIANTS = ("plain", "bazaar", "seesaw")
_cache = {}


def load(path):
    if path in _cache:
        return _cache[path]
    name = "m%d" % len(_cache)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    _cache[path] = m.Bot
    return m.Bot


def newstats():
    return dict(hands=0, vpip=0, pfr=0, faced=0, folds=0, sd=0.0, nosd=0.0, sdn=0, btn=0.0, bb=0.0, faults=0,
                fold_lost=0.0, opp_fold_won=0.0, bets=0, bets_folded=0, minclock=1e9)


def deal_holes(variant, bots, btn, deal, hand_no, clocks, me, st):
    """Hands both players their hole cards; returns (holes, round_info)."""
    if variant == "plain":
        return [[deal['priv'][p], deal['extra'][p]] for p in (0, 1)], {}
    # bazaar: simultaneous pick of one of three open market cards
    picks = []
    for p in (0, 1):
        k = 0
        if hasattr(bots[p], 'pick'):
            t = time.perf_counter()
            try:
                k = bots[p].pick({"hand": hand_no, "hole": [deal['priv'][p]], "board": [], "market": deal['market'],
                                  "button": p == btn, "variant": variant})
                if isinstance(k, bool) or k not in (0, 1, 2):
                    k = 0
                    if p == me:
                        st['faults'] += 1
            except Exception as e:
                k = 0
                if p == me:
                    st['faults'] += 1
                    print("pickerr", e)
            clocks[p] -= (time.perf_counter() - t) * 1000
        picks.append(k)
    clash = picks[0] == picks[1]
    if clash:
        holes = [[deal['priv'][p], deal['extra'][p]] for p in (0, 1)]
    else:
        holes = [[deal['priv'][p], deal['market'][picks[p]]] for p in (0, 1)]
    return holes, {"picks": picks, "clash": clash}


def extra_fields(variant, deal, info, p):
    """The round's own state fields, as player p sees them."""
    if variant == "bazaar":
        return {"market": list(deal['market']), "my_pick": info["picks"][p], "opp_pick": info["picks"][1 - p],
                "clash": info["clash"]}
    return {}


def ask_seesaw(bots, p, hand_no, holes, board, pot, btn, clocks, me, st):
    """Asks bot p for "high"/"low"; missing -> high (no fault); bad/late/exception -> high + fault."""
    if not hasattr(bots[p], 'seesaw'):
        return "high"
    state = {"hand": hand_no, "hole": list(holes[p]), "board": list(board[:5]), "pot": pot,
             "button": p == btn, "variant": "seesaw"}
    t = time.perf_counter()
    try:
        side = bots[p].seesaw(state)
    except Exception as e:
        side = None
        print("seesawerr", p == me, e)
    dt = (time.perf_counter() - t) * 1000
    clocks[p] -= dt
    if p == me:
        st['minclock'] = min(st['minclock'], clocks[p])
    if dt > 100 or clocks[p] < 0 or not isinstance(side, str) or side not in ("high", "low"):
        if p == me:
            st['faults'] += 1
        return "high"
    return side


def showdown_result(r, sides, c):
    """r = phevaluator scores (lower is better), sides = calls or None, c = chips each put in."""
    if sides is not None and sides[0] != sides[1]:
        return [0, 0]  # calls differ: split, everyone gets own chips back
    if r[0] == r[1]:
        return [0, 0]
    low = sides is not None and sides[0] == "low"
    first_wins = (r[0] > r[1]) if low else (r[0] < r[1])
    return [c[1], -c[1]] if first_wins else [-c[0], c[0]]


def play_hand(bots, btn, deal, hand_no, clocks, me, st, variant="bazaar"):
    stacks = [100, 100]
    sb = [0, 0]
    sb[btn] = 1
    sb[1 - btn] = 2
    stacks[btn] -= 1
    stacks[1 - btn] -= 2
    for p in (0, 1):
        try:
            if hasattr(bots[p], 'on_hand_start'):
                if variant == "bazaar":
                    hs = {"hand": hand_no, "button": p == btn, "hole": [deal['priv'][p]], "market": deal['market']}
                else:
                    hs = {"hand": hand_no, "button": p == btn, "hole": [deal['priv'][p], deal['extra'][p]]}
                bots[p].on_hand_start(hs)
        except Exception:
            pass
    holes, info = deal_holes(variant, bots, btn, deal, hand_no, clocks, me, st)
    board = deal['board']
    hist = []
    pot = 3
    streets = ["preflop", "flop", "turn", "river"]
    nb = [0, 3, 4, 5]
    folded = None
    my_vol = False
    my_pfr = False
    last_bettor = None
    sides = None  # seesaw calls, set once the river is dealt
    for si, stname in enumerate(streets):
        if si > 0:
            sb = [0, 0]
        if si == 3 and variant == "seesaw":
            sides = [ask_seesaw(bots, p, hand_no, holes, board, pot, btn, clocks, me, st) for p in (0, 1)]
        last_inc = 2
        to_act = btn if si == 0 else 1 - btn
        acted = [False, False]
        while True:
            p = to_act
            o = 1 - p
            tc = sb[o] - sb[p]
            if acted[p] and tc == 0:
                break
            if stacks[p] == 0 or (stacks[o] == 0 and tc == 0):
                break
            legal = ["fold", "call"] if tc > 0 else ["check"]
            minr = sb[o] + max(last_inc, 2)
            maxr = sb[p] + stacks[p]
            if stacks[p] > tc and stacks[o] > 0:
                legal.append("raise")
            s = {"hand": hand_no, "street": stname, "hole": list(holes[p]), "board": board[:nb[si]], "pot": pot,
                 "to_call": min(tc, stacks[p]), "my_stack": stacks[p], "opp_stack": stacks[o],
                 "my_street_bet": sb[p], "opp_street_bet": sb[o], "legal": legal,
                 "history": [[h[0], "me" if h[1] == p else "opp", h[2], h[3]] for h in hist],
                 "clock_ms": int(clocks[p]), "button": p == btn, "variant": variant}
            s.update(extra_fields(variant, deal, info, p))
            if sides is not None:
                s["my_side"], s["opp_side"] = sides[p], sides[1 - p]
            if "raise" in legal:
                s["min_raise"] = min(minr, maxr)
                s["max_raise"] = maxr
            t = time.perf_counter()
            try:
                a = bots[p].act(s)
            except Exception as e:
                a = None
                print("acterr", p == me, e)
            dt = (time.perf_counter() - t) * 1000
            clocks[p] -= dt
            if p == me:
                st['minclock'] = min(st['minclock'], clocks[p])
            act = a.get("action") if isinstance(a, dict) else None
            bad = False
            if dt > 100 or clocks[p] < 0 or act not in legal:
                bad = True
            if act == "raise" and not bad:
                amt = a.get("amount")
                if isinstance(amt, bool) or not isinstance(amt, int) or amt < s["min_raise"] or amt > maxr:
                    bad = True
            if bad:
                if p == me:
                    st['faults'] += 1
                act = "check" if "check" in legal else "fold"
            if p == me:
                if si == 0 and act in ("call", "raise"):
                    my_vol = True
                if si == 0 and act == "raise":
                    my_pfr = True
                if si > 0 and tc > 0:
                    st['faced'] += 1
                    if act == "fold":
                        st['folds'] += 1
                if si > 0 and act == "raise":
                    st['bets'] += 1
            if p != me and si > 0 and tc > 0 and act == "fold" and last_bettor == me:
                st['bets_folded'] += 1
            acted[p] = True
            if act == "fold":
                folded = p
                hist.append([stname, p, "fold", 0])
                break
            if act == "check":
                hist.append([stname, p, "check", 0])
            elif act == "call":
                c = min(tc, stacks[p])
                stacks[p] -= c
                sb[p] += c
                pot += c
                hist.append([stname, p, "call", sb[p]])
            else:
                inc = amt - sb[o]
                last_inc = max(last_inc, inc)
                add = amt - sb[p]
                stacks[p] -= add
                sb[p] = amt
                pot += add
                hist.append([stname, p, "raise", amt])
                last_bettor = p
                acted = [False, False]
                acted[p] = True
            to_act = o
        if folded is not None:
            break
    c = [100 - stacks[0], 100 - stacks[1]]
    if folded is not None:
        w = 1 - folded
        res = [0, 0]
        res[w] = c[folded]
        res[folded] = -c[folded]
        sd = False
    else:
        r = [ev(*holes[p], *board) for p in (0, 1)]
        res = showdown_result(r, sides, c)
        sd = True
    for p in (0, 1):
        try:
            if hasattr(bots[p], 'on_hand_end'):
                he = {"hand": hand_no, "delta": res[p], "showdown": sd, "board": list(board),
                      "opp_hole": list(holes[1 - p]) if sd else None}
                if sides is not None:
                    he.update({"my_side": sides[p], "opp_side": sides[1 - p]})
                if variant == "bazaar":
                    he.update({"my_pick": info["picks"][p], "opp_pick": info["picks"][1 - p], "clash": info["clash"]})
                bots[p].on_hand_end(he)
        except Exception as e:
            print("enderr", e)
    st['hands'] += 1
    st['vpip'] += my_vol
    st['pfr'] += my_pfr
    if sd:
        st['sd'] += res[me]
        st['sdn'] += 1
    else:
        st['nosd'] += res[me]
        if folded == me:
            st['fold_lost'] += res[me]
        else:
            st['opp_fold_won'] += res[me]
    if btn == me:
        st['btn'] += res[me]
    else:
        st['bb'] += res[me]
    return res


def match(Apath, Bpath, n, seed, variant="bazaar"):
    """One duplicate match of n deals; returns (bb/100 for A, stats for A)."""
    assert variant in VARIANTS, variant
    A = load(Apath)
    B = load(Bpath)
    rnd = random.Random(seed)
    deals = []
    for i in range(n):
        d = [r + s for r in R for s in "cdhs"]
        rnd.shuffle(d)
        deals.append({"priv": [d[0], d[1]], "market": d[2:5], "extra": [d[5], d[6]], "board": d[7:12]})
    tot = 0
    st = newstats()
    for half in (0, 1):
        random.seed(seed * 7 + half)
        bots = [A(), B()] if half == 0 else [B(), A()]
        me = 0 if half == 0 else 1
        for b in bots:
            try:
                if hasattr(b, 'on_match_start'):
                    b.on_match_start({"variant": variant})
            except Exception as e:
                print("starterr", e)
        clocks = [15 * n + 500.0] * 2
        for i, dl in enumerate(deals):
            btn = i % 2  # same seat and cards per index; the bots swap indexes between halves
            r = play_hand(bots, btn, dl, i, clocks, me, st, variant)
            tot += r[me]
    return tot * 25 / n, st
