"""test_extras.py N [first seed]: casino, medals, alchemy, inns, skills and spells, every mode, checked against the rules they must keep."""
import sys; sys.path.insert(0,'.'); from dq8rando import *
from collections import Counter
N,S0=int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0; d=Disc(SRC); IT=load_items(d); T={n:d.table(n) for n in ('casinolist1.bin','medallist1.bin','renkin_recipe5.bin','innlist1.bin','skilllist6.bin','magiclist3.bin','p_paramlist6.bin','itemdat2.bin')}
off={k:'off' if 'off' in v else v[0] for k,v in SETTINGS.items()}; off['difficulty']=0
def built(s,**kw):
    pa,_=build(d,s,dict(off,**kw)); iv=sorted((o,o+len(b)) for o,b in pa); assert all(a[1]<=b[0] for a,b in zip(iv,iv[1:])); g={o:b for o,b in pa}
    for n in T:                                         # every copy on the disc gets the same bytes
        c=[g.get(o) for o,_ in d.where(n)]; assert len({x is None for x in c})==1,n; assert c[0] is None or all(x[:len(y)]==y[:len(x)] for x in c for y in c)
    return {n:g.get(d.where(n)[0][0],T[n]) for n in T}
same=lambda a,b,free: all(x==y for k,(x,y) in enumerate(zip(a,b)) if not free(k))
pairs=[p for p in struct.iter_unpack('<2H',T['skilllist6.bin'][0x810:0x810+220])]; assert len(pairs)==55 and all(all(p) for p in pairs)
for s in range(S0,S0+N):
    for m in SETTINGS['prizes'][1:]:
        t=built(s,prizes=m); c,b=t['casinolist1.bin'],t['medallist1.bin']; C,B=T['casinolist1.bin'],T['medallist1.bin']; its=[struct.unpack_from('<2I',c,0x40+80*k+8*j) for k in range(2) for j in range(6)]; med=[struct.unpack_from('<2H',b,0x30+4*k) for k in range(11)]
        assert same(c,C,lambda k:k>=0x40 and (k-0x40)%80<48 and (k-0x40)%80%8<4) and same(b,B[:len(b)],lambda k:k>=0x30 and k%4>1); a=[i for i,_ in its]+[i for _,i in med]; assert len(set(a))==23 and all(i in IT for i in a)
        for i,cost in its: k=next(k for k in range(359) if struct.unpack_from('<H',t['itemdat2.bin'],0x40+48*k)[0]==i); assert struct.unpack_from('<I',t['itemdat2.bin'],0x40+48*k+0x2c)[0]<=cost*10
    for m in SETTINGS['alchemy'][1:]:
        t=built(s,alchemy=m)['renkin_recipe5.bin']; assert same(t,T['renkin_recipe5.bin'],lambda k:k>=0x24 and (k-0x24)%40<2)
        R,O=recipes(t),recipes(T['renkin_recipe5.bin']); assert all(r[0] in IT and r[0] not in r[1:] for r in R); to={}
        for r,o in zip(R,O): assert to.setdefault(o[0],r[0])==r[0]
        assert len(set(to.values()))==len(to); assert m=='random' or sorted(to)==sorted(to.values())
    t=built(s,inns=True)['innlist1.bin']
    for k in range(20): a,b=(struct.unpack_from('<2H',x,0x30+8*k) for x in (T['innlist1.bin'],t)); assert a[0]==b[0] and (b[1]==0)==(a[1]==0) and b[1]<=3*a[1]+1
    for m in SETTINGS['skills'][1:]:
        t=built(s,skills=m)['skilllist6.bin']; O=T['skilllist6.bin']; assert len(t)==len(O) and t[0x10+8*203:]==O[0x10+8*203:]; by={}; bo={}
        for k in range(203):
            a,b=struct.unpack_from('<HBBH2s',O,0x10+8*k),struct.unpack_from('<HBBH2s',t,0x10+8*k); assert a[:3]==b[:3] and (a[2]<127 or a==b); who=TREES[a[0]][0]
            if a[2]<127: bo.setdefault((who,a[0] if m=='order' else 0),[]).append(a[3:]); by.setdefault((who,a[0] if m=='order' else 0),[]).append(b[3:]); by.setdefault(('t',a[0]),[]).append((a[2],b[3]))
        assert all(sorted(bo[q])==sorted(by[q]) for q in bo)
        for t0 in TREES:
            at={x:p for p,x in by['t',t0]}
            for hi,lo in pairs: assert not (hi in at and lo in at) or at[lo]<at[hi],(s,m,t0,hi,lo)
    for m in SETTINGS['spells'][1:]:
        t=built(s,spells=m); a,b=T['magiclist3.bin'],t['magiclist3.bin']; g=[]; P,Q=T['p_paramlist6.bin'],t['p_paramlist6.bin']; assert P[:0xb60]==Q[:0xb60] and P[0xda0:]==Q[0xda0:]
        for c in range(3):
            x=[struct.unpack_from('<4H',a,0x20+256*c+8*k) for k in range(32)]; y=[struct.unpack_from('<4H',b,0x20+256*c+8*k) for k in range(32)]; assert all(p[1:]==q[1:] and (p[0]==q[0] or 0<p[1]<64) for p,q in zip(x,y)); z=[q[0] for q in y if q[0]]; assert len(z)==len(set(z)); g+=[p[0] for p in x]; 
            o=0xb60+0x90*CASTERS[c]; bat=struct.unpack_from('<32H',Q,o); fl=struct.unpack_from('<16H',Q,o+0x70); known=set(struct.unpack_from('<56H',P,o)+struct.unpack_from('<16H',P,o+0x70)); new={q[0] for q in y if 0<q[1]<64}
            assert all(v in bat or v in fl for v in new),(s,m,c); assert len([v for v in bat if v])==len({v for v in bat if v})
            if m=='levels': assert sorted(p[0] for p in x)==sorted(q[0] for q in y)
        assert sorted(g)==sorted(struct.unpack_from('<H',b,0x20+256*c+8*k)[0] for c in range(3) for k in range(32)); assert P[0xbf0:0xc80]==Q[0xbf0:0xc80]                            # Yangus untouched
        assert any(struct.unpack_from('<2H',b,0x20+8*k)[0] in HEAL and struct.unpack_from('<2H',b,0x20+8*k)[1]<=10 for k in range(32))
print(N,'seeds pass from',S0)
raw=d.read(*INDEX2); was=HD6(raw).files
for s in range(S0,S0+N*10):                             # music: names keep their place, every song still exists once, jingles and everything else untouched
    pa,g=roll_music(d,random.Random(s)); b=bytearray(raw)
    for o,x in pa: b[o-INDEX2[0]:o-INDEX2[0]+len(x)]=x
    now=HD6(bytes(b)).files; assert [n for n,*_ in now]==[n for n,*_ in was] and sorted(x[1:] for x in now)==sorted(x[1:] for x in was) and len(g)>30
    assert all(a==c or re.fullmatch(r'wav/bgm/bg_0(0[3-9]|[1-3]\d|4[0-5]).mwv',a[0]) for a,c in zip(was,now))
print('music passes')
for s in range(S0,S0+N*3):                              # sizes: same length, never the heroes, only the three numbers change, sensible limits, variants alike
    for m in SETTINGS['sizes'][1:]:
        pa,g=roll_sizes(d,random.Random(s),m); assert len(g)>50 and len(pa)==len(g); names=[n for n,_ in g]; assert not [n for n in names if re.match(r'c\d',n)]
        assert all(.2<=f<=2 for _,f in g),(s,m,[x for x in g if not .2<=x[1]<=2]); assert all((re.match(r'(en|b)\d',n) or n in BEASTS) if m=='monsters' else True for n in names)
        for o,b in pa: a=d.read(o,len(b)); v=re.findall(rb'\d\.\d\d',b); assert SCALE.fullmatch(a) and len(a)==len(b) and len(v)==3 and len(set(v))==1 and re.sub(rb'\d\.\d\d',b'1.00',b)==a
print('sizes pass')
mon,tile=d.table('btl_monster_param_10.bin'),d.table('tiledata_10.bin'); _,_,at,slots,sets,wild,_=monster_data(d); own=motions(d); word=action_names(d); mv=lambda b,i:struct.unpack_from('<6H',b,at[i]+98); H=lambda b,o:struct.unpack_from('<H',b,o)[0]; users={}
for i in wild&set(own):
    for m in mv(mon,i): users.setdefault(m,[]).append(i)
size=sizes(d); told=0
for s in range(S0,S0+N*20):
    q,g=roll_tricks(d,mon,tile,random.Random(s)); assert len(g)>200 and len(q)==len(mon); hit={at[i] for _,i,_ in g}; told+=sum(len(v) for *_,v in g)
    for k in range(80,80+128*603,128):                  # only moves and MP change, only for roaming monsters
        a,b=mon[k:k+128],q[k:k+128]; assert a==b if k not in hit else a[:48]+a[52:98]+a[110:]==b[:48]+b[52:98]+b[110:]
    for L,i,v in g:
        assert ATTACK in mv(q,i) or ATTACK not in mv(mon,i) or mv(mon,i).count(ATTACK)<3
        for a,b in v: assert set.intersection(*[own[u] for u in users[b]])<=own[i] and not NO_TRICK.search(word[b]) and b!=ATTACK
    q,t,g=roll_arena(d,mon,tile,random.Random(s)); a=0x6310+16*76; assert t[:a]==tile[:a] and t[a+16*24:]==tile[a+16*24:]; ids={H(tile,a+16*n+4*j) for n in range(24) for j in range(3)}
    assert sorted(H(t,a+16*n+4*j) for n in range(24) for j in (0,1,2)) and {H(t,a+16*n+4*j) for n in range(24) for j in range(3)}==ids
    for k in range(80,80+128*603,128): assert mon[k:k+128]==q[k:k+128] or H(mon,k+122) in ids
    for was,now in g:                                   # each place keeps its numbers, each team fits
        assert sum(size[i][0] for i in now)<=129 and sum(size[i][1]+size[i][2]*now.count(i) for i in set(now))<=1816
        for x,y in zip(was,now): assert mon[at[x]+44:at[x]+48]==q[at[y]+44:at[y]+48] and mon[at[x]+52:at[x]+64]==q[at[y]+52:at[y]+64] and any(mv(q,y))
print('monster moves and arena pass, new moves per seed',told//(N*20))
for s in range(S0,S0+N):                                # colours: only palette bytes, never the see-through value, heroes alike in all their files
    for m in SETTINGS['colours'][1:]:
        pa,g=roll_colours(d,random.Random(s),m); assert len(g)>150 and len({o for o,_ in pa})==len(pa); names=dict(g); assert all(re.match(r'(en|b)\d',n) or n in BEASTS for n in names); iv=sorted((o,o+len(b)) for o,b in pa); assert all(a[1]<=b[0] for a,b in zip(iv,iv[1:]))
        for o,b in pa[::7]: a=d.read(o,len(b)); assert a[3::4]==b[3::4] and len(b)%64==0
print('colours pass')
kinds=set(); pairs2=0; BG=list(SOLO)+[x for k in MINI for x in k]
for s in range(S0,S0+N*10):                             # twins: only bosses that stood alone, never the giants, those that change form or those with a certain drop; no other fight changes
    a={o:b for o,b in build(d,s,dict(off,bosses='random'))[0]}; b={o:b for o,b in build(d,s,dict(off,bosses='random',twins=True))[0]}; k=d.where('tiledata_10.bin')[0][0]; mm=b[d.where('btl_monster_param_10.bin')[0][0]]; assert set(a)==set(b)
    assert all(x==y for i,(x,y) in enumerate(zip(a[k],b[k])) if (i-0x6310)//16 not in BG or i<0x6310)
    for g in BG:
        x,y=(struct.unpack_from('<8H',z[k],0x6310+16*g) for z in (a,b)); assert x[:2]==y[:2] and y[4:]==x[4:]
        if y[2]!=65535: assert y[2]==y[0] and y[1]==y[3]==0 and y[0] not in PHASES and y[0] not in CREW and y[0] not in (308,291,339) and not mm[at[y[0]]+78]; kinds.add(y[0]); pairs2+=1
assert pairs2; print('twins pass',len(kinds),'kinds of twin bosses')

# the finale: only the two spare records, their bodies and the two groups change; nobody who changes form, calls for help or runs; strength like the original's
for s in range(S0,S0+N):
    for m in SETTINGS['finale'][1:]:
        pa,g=build(d,str(s),dict(off,finale=m)); q=dict(pa); W=lambda n:d.where(n)[0][0]; t,b,i=q[W('tiledata_10.bin')],q[W('btl_monster_param_10.bin')],q[W('btl_monster_id_6.bin')]; O=[d.table(n) for n in ('tiledata_10.bin','btl_monster_param_10.bin','btl_monster_id_6.bin')]; at=monster_data(d)[2]
        assert len(q)==len([x for n in ('tiledata_10.bin','btl_monster_param_10.bin','btl_monster_id_6.bin') for x in d.where(n)]); assert t[:0x6310+16*65]==O[0][:0x6310+16*65] and t[0x6310+16*67:]==O[0][0x6310+16*67:len(t)]
        assert {k for k in at if b[at[k]:at[k]+128]!=O[1][at[k]:at[k]+128]}=={442,444} and len(i)==len(O[2]) and sum(i[k:k+128]!=O[2][k:k+128] for k in range(0x40,len(i)-127,128))==2
        for r,x in ((442,430),(444,443)):
            S=lambda B,k:struct.unpack_from('<7I',B,at[k]+44); mv=struct.unpack_from('<6H',b,at[r]+98); assert struct.unpack_from('<H',b,at[r]+122)[0]==r and not set(mv)&(set(range(194,218))|RUNAWAY|set(STORY_CALLS)) and .5<=S(b,r)[0]/S(O[1],x)[0]<=2 and S(b,r)[4]<1000 and S(b,r)[3]<=1.3*S(O[1],x)[3]+1,(s,m,S(b,r))
print('finale pass')
