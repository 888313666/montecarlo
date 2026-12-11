"""Benchmark a bot against an opponent pool in duplicate matches, on 11 processes.

    python bench/bench.py main.py                     # vs the default pool, round-1 rule
    python bench/bench.py main.py -m 80 -o v3,round1  # head-to-head, more matches
    python bench/bench.py main.py -v plain            # the warm-up game without extra rule
"""
import argparse, glob, os, statistics, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import engine


def label(path):
    """bench/opps/v3.py -> v3, rounds/round1/main.py -> round1"""
    base = os.path.basename(path)[:-3]
    rounds_dir = os.path.basename(os.path.dirname(os.path.dirname(path)))
    return os.path.basename(os.path.dirname(path)) if base == "main" and rounds_dir == "rounds" else base


def default_pool():
    return sorted(glob.glob(os.path.join(HERE, "opps", "*.py"))) + \
        sorted(glob.glob(os.path.join(ROOT, "rounds", "*", "main.py")))


def resolve(name):
    if name.endswith(".py"):
        return os.path.abspath(name)
    for path in default_pool():
        if label(path) == name:
            return path
    sys.exit("unknown opponent: %s (pool: %s)" % (name, ", ".join(label(p) for p in default_pool())))


def run(args):
    cand, opp, n, seed, variant = args
    bb, st = engine.match(cand, opp, n, seed, variant)
    return opp, bb, st


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("candidate", help="bot file to test, e.g. main.py")
    ap.add_argument("-m", "--matches", type=int, default=30, help="matches per opponent (default 30)")
    ap.add_argument("-n", "--deals", type=int, default=50, help="deals per match: 50 settlement, 20 lap (default 50)")
    ap.add_argument("-o", "--opps", help="comma list of opponents: pool names or .py paths (default: whole pool)")
    ap.add_argument("-v", "--variant", default="bazaar", choices=engine.VARIANTS, help="rule set (default bazaar)")
    a = ap.parse_args()
    cand = os.path.abspath(a.candidate)
    opps = [resolve(o) for o in a.opps.split(",")] if a.opps else default_pool()
    tasks = [(cand, o, a.deals, 1000 + s, a.variant) for o in opps for s in range(a.matches)]
    with Pool(11) as p:
        res = p.map(run, tasks, chunksize=1)
    agg = {}
    for opp, bb, st in res:
        x = agg.setdefault(opp, {"bb": [], "st": engine.newstats()})
        x["bb"].append(bb)
        for k, v in st.items():
            x["st"][k] = min(x["st"][k], v) if k == "minclock" else x["st"][k] + v
    print("%s vs pool, %s, %d matches x %d deals" % (label(cand), a.variant, a.matches, a.deals))
    print("%-14s %8s %6s | %4s %4s %5s %7s %7s %7s %5s %5s" % (
        "opp", "bb/100", "se", "vpip", "pfr", "f2b", "sd", "nosd", "foldL", "clk", "flt"))
    capped = []
    for opp, x in agg.items():
        m = statistics.mean(x["bb"])
        se = statistics.pstdev(x["bb"]) / len(x["bb"]) ** 0.5
        s = x["st"]
        capped.append(max(-150, min(150, m)))
        print("%-14s %8.1f %6.1f | %4.0f %4.0f %5.0f %7.0f %7.0f %7.0f %5.0f %5d" % (
            label(opp), m, se, 100 * s['vpip'] / s['hands'], 100 * s['pfr'] / s['hands'],
            100 * s['folds'] / max(1, s['faced']), s['sd'], s['nosd'], s['fold_lost'], s['minclock'], s['faults']))
    print("CAPPED MEAN %.1f   uncapped mean %.1f" % (
        statistics.mean(capped), statistics.mean(statistics.mean(x['bb']) for x in agg.values())))


if __name__ == "__main__":
    main()
