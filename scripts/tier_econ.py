import sys
sys.path.insert(0, r'D:\AI_Work\CasesMod\scripts')
from collections import defaultdict
import sim_scanner_pool as S

cfg = S.load_config()
items = S.collect("item")
items.update(S.collect("item_modifier"))
cache = {}

def econ(name):
    props = S.effective(name, items, cache)
    try:
        return int(float(props.get("EconomicValue", "0") or 0))
    except Exception:
        return 0

# калибровка: EconomicValue у известного tech-тира
bytier = {}
for name in sorted(items):
    props = S.effective(name, items, cache)
    tags = {t.strip().upper() for t in (props.get("Tags") or "").split(",")}
    tier = None
    for tname in ("T0", "T1", "T2", "T3"):
        if tname in tags:
            tier = tname
            break
    if tier:
        bytier.setdefault(tier, []).append((econ(name), name))

for t in ("T0", "T1", "T2", "T3"):
    vals = sorted(v for v, n in bytier.get(t, []))
    if vals:
        import statistics
        print(t, "n=", len(vals), "min=", vals[0], "med=", int(statistics.median(vals)),
              "p90=", vals[int(len(vals) * 0.9)], "max=", vals[-1])
