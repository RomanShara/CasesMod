import sys
sys.path.insert(0, r'D:\AI_Work\CasesMod\scripts')
from collections import Counter
import sim_scanner_pool as S

cfg = S.load_config()
if cfg:
    S.TIER_RULES[:] = cfg["tier_rules"] or S.TIER_RULES
    S.TECH_TYPE_TO_CASE.clear()
    S.TECH_TYPE_TO_CASE.update(cfg["tech"] or S.TECH_TYPE_TO_CASE)

items = S.collect("item")
items.update(S.collect("item_modifier"))
cache = {}
# источник тира для каждого accepted
src_of = {}
for name in sorted(items):
    props = S.effective(name, items, cache)
    ln = name.lower()
    # фильтры как в main (упрощённо): пропускаем блоки/квест/креатив/чёрный список/категории
    cat = S.classify(name, props)
    if cat not in S.INCLUDED:
        continue
    hit_rule = None
    for prefix, case in S.TIER_RULES:
        if ln.startswith(prefix):
            hit_rule = (prefix, case)
            break
    tags = {t.strip().upper() for t in (props.get("Tags") or "").split(",")}
    techt = None
    for tname, case in S.TECH_TYPE_TO_CASE.items():
        if tname in tags:
            techt = (tname, case)
            break
    if hit_rule:
        src = "rule:%s->%d" % hit_rule
    elif techt:
        src = "tech:%s->%d" % techt
    else:
        src = "default->3"
    src_of[name] = src

c = Counter(src_of.values())
print("=== источники тиров (accepted, без фильтров блоков/квестов) ===")
for k in sorted(c):
    print(" ", k, c[k])

# детализация default->3 по категориям
print("=== default->3 по категориям ===")
cc = Counter()
examples = {}
for name, s in src_of.items():
    if s == "default->3":
        props = S.effective(name, items, cache)
        cat = S.classify(name, props)
        cc[cat] += 1
        examples.setdefault(cat, []).append(name)
print(dict(cc))
for cat in sorted(examples):
    print("---", cat, len(examples[cat]))
    print("   ", examples[cat][:12])
