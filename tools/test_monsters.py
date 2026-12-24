"""test_monsters.py N [first]: many seeds of monsters + drops + bosses + gear resale, checked against the untouched game."""
import sys; sys.path.insert(0,'.'); from dq8rando import *
d=Disc(SRC,'disc/DATA'); it=load_items(d); N=int(sys.argv[1]) if len(sys.argv)>1 else 40; S0=int(sys.argv[2]) if len(sys.argv)>2 else 0; NAME=sys.argv[3] if len(sys.argv)>3 else 'peak'; OPT=PRESETS[NAME]; WILD=NAME=='chaos'; swing=[9,0]
P=d.table('btl_monster_param_10.bin'); p,t,at,slots,sets,wild,scripted=monster_data(d); H=lambda b,o:struct.unpack_from('<H',b,o)[0]
par=d.table('p_paramlist6.bin'); D=d.table('itemdat2.bin'); act=d.table('btl_action_def_18.bin'); sp0=d.table('btl_eventinfo.bin'); size=sizes(d)
sell=lambda dat,i:next(struct.unpack_from('<I',dat,0x6c+48*k)[0] for k in range(359) if H(dat,0x40+48*k)==i)
tiles=lambda T:[[H(T,o) for o in slots[10*k:10*k+10] if H(T,o) in at] for k in range(395)]
worst=lambda T:max(sum(sorted((size[i][0] for i in x if i in size),reverse=True)[:3]) for x in tiles(T)); W=[]
st=lambda Q,i:struct.unpack_from('<7I',Q,at[i]+44); mv=lambda Q,i:struct.unpack_from('<6H',Q,at[i]+98)
grp=lambda T,g:[(H(T,0x6310+16*g+4*j),H(T,0x6312+16*g+4*j)) for j in range(4) if H(T,0x6310+16*g+4*j)!=65535]
pool=(wild|{HOUNDS})-AREA_MONSTERS-(set() if OPT['metals'] else METALS)-(set() if OPT['mimics'] else {122,210,211}); worth={struct.unpack_from('<H',D,0x40+48*k)[0]:struct.unpack_from('<I',D,0x44+48*k)[0] for k in range(359)}.__getitem__; vary=set(range(32,34))|{35,36,37}|set(range(38,65)); memw=0; hardest=0; seen={}
ids={H(P,o+32):i for i,o in at.items()}
def mem(ms): return sum(size[m][1]+size[m][2]*min(n,7) for m,n in ms)
base_mem=max(mem(grp(t,g)) for g in range(31,70))
for s in range(S0,S0+N):
    R=lambda q:random.Random(f'{s}:{q}')
    q,tile,hab,to,log=roll_monsters(d,P,R('monsters'),False,OPT['monsters'],OPT['strength'],OPT['metals'],OPT['mimics']); fights={to.get(H(t,o)) for o in sets if (o-0x6310)//16>30}; assert set(to)==set(to.values())==pool and all(a!=b for a,b in to.items())
    for x,y in to.items():
        a,c=at[x],at[y]; assert q[c:c+38]==P[c:c+38]; A,C,O=st(P,x),st(q,y),st(P,y); assert (P[a+34]==6)==(P[c+34]==6)
        if y in METALS: assert C[0]==O[0] and C[4]==O[4] and C[3]<=O[3] and 1<=C[5]<=60000
        elif x in METALS: assert C[0]>=30 and C[4]<600 and C[5]<2000 and 11<=q[c+38]<=45,(x,y,C,q[c+38])
        elif WILD and y not in fights and HOUNDS not in (x,y):
            src=[i for i in wild if P[at[i]+38]==q[c+38] and st(P,i)[2:]==C[2:] and st(P,i)[0]==C[0]]; L0,L1=P[a+38],q[c+38]; assert src and L1<=L0*2+6 and (L0>8 or L1<=L0*1.3+4),(s,x,y,L0,L1)
        else: assert A[0]==C[0] and A[2:]==C[2:] and C[1]>=A[1] and q[c+38]==P[a+38]
        assert not set(mv(q,y))&{182,183,184,185,186,187,188,190,382,385,386,538}
    for i,o in at.items():
        if i not in to: assert q[o:o+128]==P[o:o+128]
    for o in range(0,len(t),2):
        v,w=H(t,o),H(tile,o)
        if v!=w: assert to[v]==w and (o in slots or o in sets)
    W.append(worst(tile)); z,g=roll_drops(d,it,q,R('drops'),OPT['drops'],worth); assert (WILD or sorted(a for _,a,_ in g)==sorted(c for *_,c in g)) and not {c for _,a,c in g if a!=c and c in NOT_SOLD and WILD} and all(it[c]['cat']!=7 for *_,c in g)
    b,T,A2,sp,log=roll_bosses(d,z,tile,to,R('bosses'),OPT['bosses'],OPT['boss_strength'])
    # tutorial, scripted cutscene fight, finale, dragon trials, arena: byte for byte the original
    for g in (31,34,65,66,67,68,69,*range(76,101),*range(104,125)):
        assert T[0x6310+16*g:0x6320+16*g]==t[0x6310+16*g:0x6320+16*g],g
        for m,_ in grp(t,g):
            if m in at: assert b[at[m]:at[m]+128]==P[at[m]:at[m]+128],m
    for i in (441,442,443,444,445,446,449,450,451,456,168,149,150): assert b[at[i]:at[i]+128]==P[at[i]:at[i]+128]
    assert T[:0x6310+16*31]==tile[:0x6310+16*31]                         # the open world is untouched by bosses
    for i in to: assert b[at[i]:at[i]+128]==z[at[i]:at[i]+128]
    assert sorted(m for g in SOLO for m,_ in grp(T,g))==sorted(m for g in SOLO for m,_ in grp(t,g))
    newact={}
    for a in range(698):
        r,r0=A2[0x70+80*a:0xc0+80*a],act[0x70+80*a:0xc0+80*a]
        if r!=r0: assert a in (189,383) and r[:48]==r0[:48] and r[50:56]==r0[50:56] and r[58:]==r0[58:]; newact[a]=[H(r,48),H(r,56)]
    assert set(newact)=={189,383}
    for tab in (SOLO,MINI,TEAM):
        for k in tab:
            for g in (k if isinstance(k,tuple) else (k,)):
                old,new=grp(t,g),grp(T,g); assert old and new and old[0][0]!=new[0][0]
                keep=[H(P,at[m]+72+2*j) for m,_ in old for j in (0,1) if P[at[m]+76+j]==0 and H(P,at[m]+72+2*j) and m not in wild]
                have=[H(b,at[m]+72+2*j) for m,_ in new for j in (0,1) if b[at[m]+76+j]==0 and H(b,at[m]+72+2*j)]
                assert not set(keep)-set(have),(s,g,keep,have)               # certain drops stay certain
                for m,n in new:
                    chain=(m,)+PHASES.get(m,())
                    for i in chain:
                        assert not set(mv(b,i))&RUNAWAY or m in wild; x=st(b,i); assert x[0]>=1 and b[at[i]:at[i]+38]==P[at[i]:at[i]+38]
                        for a in mv(b,i):
                            assert x[1]>=act[0x70+80*a]
                            if 194<=a<=217:                              # a phase change leads to a phase scaled the same way
                                nx=ids[H(act,0x70+80*a+48)]; assert nx in chain,(m,a,nx); assert st(b,nx)==st(b,m) or st(b,nx)[0]==st(b,m)[0]
                        assert b[at[i]+72:at[i]+79]==b[at[m]+72:at[m]+79]
                if tab is not TEAM:
                    o,n=old[0][0],new[0][0]; x,y=st(P,o),st(b,n); f=(y[0]/x[0],y[3]/max(1,x[3])); swing=[min(swing[0],*f),max(swing[1],*f)]; assert (x[0]==y[0] and x[2:]==y[2:]) if not WILD else (.6<=f[0]<=1.42 and .7<=f[1]<=1.25 and x[2]==y[2] and x[4:]==y[4:]),(s,g,x,y); assert old[0][1]==new[0][1]
                else:
                    hp=lambda Q,G:sum(st(Q,m)[0] for m,_ in G if m in sum(MAINS.values(),())); assert abs(hp(P,old)/hp(b,new)-1)<.02 or WILD and .6<=hp(b,new)/hp(P,old)<=1.42
                    x=lambda Q,G,k:max(st(Q,m)[k] for m,_ in G if m in sum(MAINS.values(),())); assert (.4 if WILD else .55)<x(b,new,3)/x(P,old,3)<(1.65 if WILD else 1.35),(s,g,x(b,new,3)/x(P,old,3))
                    call={36:[ids[v] for v in newact[189]],55:[ids[v] for v in newact[383]]}
                    if new[0][0]==179: extra=call[36]
                    elif any(m==424 for m,_ in new): extra=[]; assert sorted(call[55])==sorted(m for m,_ in new if m!=424)
                    else: extra=[427]*2 if new[0][0]==267 else [490]*3 if new[0][0]==419 else []
                    if new[0][0]==179 or any(m==424 for m,_ in new):
                        for h in (extra or call[55]): assert h in pool and abs(b[at[h]+38]-(tab[k]-2))<=9,(s,g,h,b[at[h]+38])
                    cur=mem(new)+sum(size[m][1] for m in set(extra))
                    if cur>memw: memw=cur; hardest=(s,g,new,extra)
                    continue
                if mem(new)>memw: memw=mem(new); hardest=(s,g,new)
    # standing places name the monster that is really there
    n=struct.unpack_from('<I',sp,0)[0]; o=4
    for _ in range(n):
        num,c=struct.unpack_from('<I',sp,o)[0],struct.unpack_from('<I',sp,o+12)[0]
        if 9001<=num<=9039: assert {H(sp,o+16+32*j) for j in range(c)}=={m for m,_ in grp(T,num-9001+31)},num
        o+=16+32*c
    for g in range(47,52): m,n=grp(T,g)[0]; assert mem([(m,n)])<1800 and m not in METALS and not set(mv(b,m))&RUNAWAY
    for g in CHESTS: assert len(grp(T,g))==1 and not set(mv(b,grp(T,g)[0][0]))&RUNAWAY
    new,_=roll_gear(it,par,R('gear'),OPT['gear'],OPT['gear_cursed'],OPT['gear_fill']); assert OPT['gear_cursed'] or not {it[H(new,GEAR+16*c+2*w)]['name'] for c in range(4) for _,w,_ in SLOTS}&CURSED; dat=cap_gear_resale(par,new,D)
    for c in range(4):
        for _,w,_ in SLOTS:
            o=GEAR+16*c+2*w
            if H(par,o): assert sell(dat,H(new,o))<=sell(D,H(par,o))
print(NAME,N,'seeds pass from',S0,'| widest 3:',worst(t),'->',max(W),'| story-fight memory: original',base_mem,'-> max',memw,hardest,'(limit 2151)')
