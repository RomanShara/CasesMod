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
src_counter = Counter()
t3_sample = []

for name in sorted(items):
    props = S.effective(name, items, cache)
    ln = name.lower()
    # шорткат фильтров как в main (грубо): только классифицированные
    cat = S.classify(name, props)
    if cat not in S.INCLUDED:
        continue
    # источник тира
    src = None
    for prefix, case in S.TIER_RULES:
        if ln.startswith(prefix):
            src = ('rule', prefix, case)
            break
    if src is None:
        tags = {t.strip().upper() for t in (props.get("Tags") or "").split(",")}
        for tname, case in S.TECH_TYPE_TO_CASE.items():
            if tname in tags:
                src = ('tech', tname, case)
                break
    if src is None:
        src = ('default', '', 3)
    src_counter[(src[0], src[1], src[2])] += 1
    if src[2] == 3 and len(t3_sample) < 40 and src[0] == 'default':
        t3_sample.append(name)

print('=== источники тиров (классифицированные) ===')
for k in sorted(src_counter):
    print(' ', k, src_counter[k])
print()
print('пример default->3:', t3_sample[:40])
