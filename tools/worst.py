"""worst.py N FIRST PRESET: the fights that stray furthest from the original, and who is in them."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from simfight import *
import simfight as SF
def one(a):
    s,opt,n=a; r=seed_run(a); pa,_=build(SF.D,s,opt); got=dict(pa)
    def pk(x):
        o=SF.D.table(x); k=SF.D.where(x)[0][0]; b=got.get(k,b''); return b+o[len(b):]
    q,t,act=pk('btl_monster_param_10.bin'),pk('tiledata_10.bin'),pk('btl_action_def_18.bin'); return s,r,q,t
def who(q,i): a=AT[i]; return f"{NAME(i)}(hp{struct.unpack_from('<I',q,a+44)[0]} at{struct.unpack_from('<I',q,a+56)[0]} df{struct.unpack_from('<I',q,a+60)[0]} t{q[a+116]} mv{struct.unpack_from('<6H',q,a+98)})"
if __name__=='__main__':
    N,F,name=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; opt=PRESETS[name]
    with Pool(12,fresh) as pool:
        base=vanilla(pool); res=pool.map(one,[(s,opt,200) for s in range(F,F+N)]); A=len(AREAS); bad=[]; cnt={}
        for s,r,q,t in res:
            for j,(g,L) in enumerate(BOSS): bad.append((base[A+j][0]-r[1][j][0],'boss',s,L,NAME(H(T0,0x6310+16*g)),r[1][j],base[A+j],[(who(q,H(t,0x6310+16*g+4*k)),H(t,0x6312+16*g+4*k)) for k in range(4) if H(t,0x6310+16*g+4*k) in AT]))
            for j,(k,L) in enumerate(AREAS):
                d=base[j][0]-r[0][j][0]
                if d>.12: bad.append((d,'area',s,L,k,r[0][j],base[j],[(t[80+64*k+17+4*z],who(q,H(t,80+64*k+18+4*z))) for z in range(10) if t[80+64*k+16+4*z] and H(t,80+64*k+18+4*z) in AT]))
        for kind in ('boss','area'):
            v=sorted((b for b in bad if b[1]==kind),key=lambda b:-b[0]); print(f'\n== {kind}: lost over 25% more often than the original:',sum(b[0]>.25 for b in v),'of',N*(len(BOSS) if kind=='boss' else A))
            for b in v:
                if b[0]>.25:
                    for w in {w[0].split('(')[0] if kind=='boss' else w[1].split('(')[0] for w in b[7]}: cnt[kind,w]=cnt.get((kind,w),0)+1
            for b in v[:12]: print(f"{b[0]:.2f} seed {b[2]} L{b[3]} {b[4]} | win {b[5][0]:.2f} rounds {b[5][1]:.1f} hurt {b[5][2]:.2f} | was {b[6][0]:.2f} {b[6][1]:.1f} {b[6][2]:.2f}\n     ",'\n      '.join(map(str,b[7][:6])))
            print(sorted(((n,k[1]) for k,n in cnt.items() if k[0]==kind),reverse=True)[:14])
