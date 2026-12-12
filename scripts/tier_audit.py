import sys
sys.path.insert(0, r'D:\AI_Work\CasesMod\scripts')
from collections import Counter
import sim_scanner_pool as sim

items = sim.load_items() if hasattr(sim, 'load_items') else None
print('has load_items:', items is not None)
