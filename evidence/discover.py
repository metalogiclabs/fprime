"""Reachability, partition refinement, then minimal projection on the given fields."""
from itertools import product
def discover(n):
    initial=(0,0,'restart')
    edges={}
    todo=[initial]
    while todo:
        s=todo.pop()
        if s in edges: continue
        exposed,h,_=s
        edges[s]={}
        for a in ('send','commit_then_crash','crash_before_commit','restart'):
            alloc=a in ('send','commit_then_crash') and h<n
            out=(h+1 if alloc else 0) if a=='send' else None
            nxt=(exposed+int(alloc and a=='send'),h+int(alloc),a)
            edges[s][a]=out,nxt
            if nxt not in edges: todo.append(nxt)
    cls=dict.fromkeys(edges,0)
    while True:
        codes={}
        new={}
        for s,arcs in edges.items():
            signature=tuple((out,cls[t]) for out,t in arcs.values())
            new[s]=codes.setdefault(signature,len(codes))
        if cls==new: break
        cls=new
    valid=[]
    for mask in product([0,1],repeat=3):
        table={}
        for s,c in cls.items():
            key=tuple(x for x,b in zip(s,mask) if b)
            if table.setdefault(key,c)!=c: break
        else: valid.append(mask)
    best=min(valid,key=sum)
    print(n,len(edges),len(codes),(len(codes)-1).bit_length(),best)
    assert best==(0,1,0) and len(codes)==n+1
print("capacity reachable classes bits fields(exposed,reserved,last_operation)")
for n in [1,2,3,4,7,8,15,16,31,63,127,255]: discover(n)
