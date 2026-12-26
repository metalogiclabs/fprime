# Exhaust all policies for 3 possible transaction owners and one ID.
# A history can be unused (-1) or have one visible owner.
from itertools import combinations
def subsets(xs):
    return [set(c) for n in range(len(xs)+1) for c in combinations(xs,n)]
owners=range(3)
rows=[]
for histories in subsets([-1,*owners]):
    if not histories: continue
    def safe(policy):
        for old in histories:
            for new in policy:
                trace=([old] if old!=-1 else [])+[new]
                if len(set(trace))>1: return False
        return True
    valid=list(filter(safe,subsets(owners)))
    greatest=set.union(*valid)
    assert greatest in valid
    for t in owners:
        rows.append((bool(histories-{-1}), t in histories, bool(histories-{-1,t}), t in greatest))
# Find shortest Boolean policy over supplied features, no expected answer.
features=['used','same','different']
for size in range(4):
    fits=[]
    for idx in combinations(range(3),size):
        table={}
        for row in rows:
            key=tuple(row[i] for i in idx)
            if table.setdefault(key,row[-1])!=row[-1]: break
        else: fits.append(([features[i] for i in idx],table))
    if fits: break
print('120 policies, shortest predictors:',fits)
assert fits==[(['different'],{(False,):True,(True,):False})]
