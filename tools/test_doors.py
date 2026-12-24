"""test_doors.py N [first seed]: every door leads to a room that has a way out with that number, every room can still be reached, nothing else in the maps changes, sizes stay."""
import sys; sys.path.insert(0,'.'); from dq8rando import *
from collections import Counter
N,S0=int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0; d=Disc(SRC); F=door_files(d); T={m:(d.idx[n][0],d.read(*d.idx[n])) for m,n in F.items()}; at={o:m for m,(o,_) in T.items()}
ALL={r for v in ROOMS.values() for r in v.split()}; get=lambda t:[(x[4].decode(),int(x[2]),re.sub(rb'\s+',b' ',x[5]),x[3]) for x in DOOR.finditer(t)]
exits={r:sorted({k for q,k,*_ in get(T[r][1])}) for r in ALL}; assert all(q=='exit' for r in ALL for q,*_ in get(T[r][1])); was={m:get(t) for m,(_,t) in T.items()}
lead=lambda W:Counter((q,k) for v in W.values() for q,k,*_ in v if q in ALL)
for r in ALL: assert {k for (q,k) in lead(was) if q==r}<=set(exits[r]),r
print(len(ALL),'rooms;',sum(lead(was).values()),'doors'); same=0
for s in range(S0,S0+N):
    for mode in ('similar','random'):
        pa,moved,log=roll_doors(d,random.Random(f'{s}:doors'),mode); now=dict(was)
        for o,b in pa:
            m=at[o]; t=T[m][1]; assert len(b)==len(t); now[m]=get(b); assert re.sub(rb'\s+',b' ',DOOR.sub(b'#',b)).strip()==re.sub(rb'\s+',b' ',DOOR.sub(b'#',t)).strip(),m
        for m in T:
            assert len(now[m])==len(was[m])
            for (q,k,z,y),(q2,k2,z2,y2) in zip(was[m],now[m]): assert (z,y)==(z2,y2) and (q in ALL)==(q2 in ALL) and (q in ALL or (q,k)==(q2,k2)) and (q2 not in ALL or k2 in exits[q2]),(s,m,q,q2)
        a,b=lead(was),lead(now); assert set(a)==set(b),(s,mode)          # every way into every room still exists somewhere
        kind={r:k for k,v in ROOMS.items() for r in v.split()}
        for m,r,q in log: assert (kind[r]=='well')==(kind[q]=='well') and (mode=='random' or kind[r]==kind[q])
print(N,'seeds pass from',S0)
