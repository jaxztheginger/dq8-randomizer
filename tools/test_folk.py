"""test_folk.py N [first seed]: townsfolk looks, both modes: same file sizes, only the model number changes, no scene needs more memory, nobody tiny stands still."""
import sys; sys.path.insert(0,'.'); from dq8rando import *
N,S0=int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0; d=Disc(SRC); who=cast(d); F={d.idx[n][0]:(n,d.read(*d.idx[n])) for n in d.idx if n.startswith(FOLK)}
row=re.compile(rb'(PROGRESS|DISPOSITION)\s+([^;]*);'); P=lambda t:[(m[1],[x.strip() for x in m[2].split(b',')]) for m in row.finditer(t)]; size=lambda k:who[k][1] if k in who else 0
for s in range(S0,S0+N):
    for mode in ('people','anyone'):
        pa,log=roll_folk(d,random.Random(f'{s}:folk'),mode); assert len(pa)>150,len(pa)
        for o,b in pa:
            n,t=F[o]; assert len(b)==len(t); A,B=P(t),P(b); assert len(A)==len(B); sc=[]
            for (x,p),(y,q) in zip(A,B):
                assert x==y and p[:1]+p[2:]==q[:1]+q[2:],n
                if x==b'PROGRESS': assert p==q; sc.append([set(),set()]); continue
                a,c=int(p[1]),int(q[1]); sc[-1][0].add(a); sc[-1][1].add(c)
                if a!=c:
                    assert p[2]==b'0' and p[8]==b'""',(n,p); assert STAND in who[c][2] and WALK in who[c][2]; assert who[c][3]<=15 and (mode=='anyone' or not monster_like(who[c][0])); assert p[7]!=b'0' or who[c][0] not in ('chara/c007a.chr','chara/sraim.chr'),(n,q)
            for a,c in sc: assert len(a)==len(c) and sum(map(size,c))<=sum(map(size,a)),n
print(N,'seeds pass from',S0,'-',len(pa),'places')
