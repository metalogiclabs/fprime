# Independent union-of-forbidden-edges test over all binary relations
# for two histories, two images, two keys and two transaction owners.
from itertools import product
def edges(n,m):
    return [set(a for i,a in enumerate(product(range(n),range(m))) if mask>>i&1) for mask in range(1<<(n*m))]
images=edges(2,2)
rels=edges(2,4)
count=0
for paths in images:
    for seen in rels:
        allowed={(s,a) for s,a in product(range(2),range(4))
                 if all((h,a^1) not in seen for h,z in paths if z==s)}
        for future in rels:
            ok=all((s,b^1) not in future for h,s in paths for j,b in seen if h==j)
            assert ok==(future<=allowed)
            count+=1
print(count,'relation triples passed')
