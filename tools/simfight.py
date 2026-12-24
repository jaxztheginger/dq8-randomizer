"""simfight.py N FIRST PRESET [setting=value ...]: plays out battles from real builds (tools/fight.c) and compares them with the untouched game.
Whole journey, spells, healing, group sizes, turn order, shop gear and found gear. One line per stretch of the journey, then the bosses."""
import sys,ctypes as C,statistics as S,os; from multiprocessing import Pool; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from dq8rando import *
import dq8rando as RR
so=os.path.join(HERE,'build/sim/fight.so'); src=os.path.join(HERE,'tools/fight.c')
if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.makedirs(os.path.dirname(so),exist_ok=True); os.system(f'gcc -O2 -w -shared -fPIC -o {so} {src} -lm')
LIB=C.CDLL(so); i32,f32=C.c_int32,C.c_float
class Move(C.Structure): _fields_=[('kind',i32),('all',i32),('mp',i32),('a',f32),('b',f32)]
class Mon(C.Structure): _fields_=[(k,i32) for k in 'hp mp agi atk df lv turns regen'.split()]+[('mv',Move*6)]
class Spell(C.Structure): _fields_=[('lo',f32),('hi',f32),('all',i32),('mp',i32)]
class Hero(C.Structure): _fields_=[(k,i32) for k in 'hp mp agi atk df'.split()]+[('mult',f32),('nh',i32),('na',i32),('zing',i32),('heal',Spell*6),('att',Spell*10)]
class Slot(C.Structure): _fields_=[('w',i32),('lo',i32),('hi',i32),('id',i32)]
class Tile(C.Structure): _fields_=[('s',Slot*10)]+[(k,i32) for k in 'p2 p3 max pw pn'.split()]+[('pid',i32*4),('pc',i32*4)]
LIB.fight.argtypes=[C.POINTER(Tile),C.POINTER(Mon),C.POINTER(Hero),C.c_int,C.c_int,C.c_uint64,C.c_double,C.c_int,C.POINTER(C.c_double)]
NONE,PHYS,FIXED,LEVEL,HEAL,SLEEP,PARA,DEATH,SKIP,CRIT,PSYCHE,FLEE,SLAM,BLAST,FULLHEAL,CALL,DMGADD=range(17)
FACT={129:1.5,139:1.5,264:.8,286:.5,364:.5,376:.5,404:1.1,405:1.3,423:.5,424:.7,492:1.3,493:1.25,**{k:1.25 for k in range(159,175)}}
LEV={109:(3,10),110:(2,30),406:(2,30),407:(3,0),417:(2,10),418:(2,20),419:(2.5,0),420:(3,0)}
def move_table(act):
    out={}
    for m in range(698):
        r=act[0x70+80*m:0xc0+80*m]; e,i=r[15],r[14]; al=int(r[2]>1); lo,hi=struct.unpack_from('<2H',act,56112+18*i+10) if i<124 else (0,0); mp=r[0]; k=NONE; a=b=0
        if m in (153,154): k,a=CRIT,1
        elif m in (229,399): k,a,b=DMGADD,.5,150 if m==229 else 67
        elif m in LEV: k,(a,b)=LEVEL,LEV[m]
        elif m==125: k,a=SLAM,.8
        elif m==175: k,a,b=BLAST,.25,0
        elif m==596: k,a=DEATH,.5
        elif m==176 or m==177: k=FLEE
        elif m in (178,179,180,379): k=CALL
        elif m in (262,389,390,391,494): k,a=PSYCHE,{390:4,391:4,494:2}.get(m,1)
        elif e==1 and i in (0,): k,a=PHYS,FACT.get(m,1)
        elif e==1: k,a,b=FIXED,lo,hi
        elif e==2: k,a,b=HEAL,lo,hi
        elif e==66: k,a,b=HEAL,999,999
        elif e in (9,10): k,a=SLEEP,.35
        elif e==3: k,a=DEATH,.12
        elif e in (20,21,28): k,a=SKIP,.35
        out[m]=(k,al,0 if mp==255 else mp,a,b)
    return out
D=Disc(SRC); IT=load_items(D); P0,T0,AT,SL,SE,WILD,_=monster_data(D); H=lambda b,o:struct.unpack_from('<H',b,o)[0]; PAR=D.table('p_paramlist6.bin'); SH=D.table('shoplist1.bin'); DAT=D.table('itemdat2.bin'); ACT0=D.table('btl_action_def_18.bin'); CFG=D.table('treasurelist4.cfg')
WORTH={H(DAT,0x40+48*k):struct.unpack_from('<I',DAT,0x44+48*k)[0] for k in range(359)}; ID=sorted(AT); IX={i:k for k,i in enumerate(ID)}; NAME=lambda i:P0[AT[i]:AT[i]+32].split(b'\0')[0].decode('latin1')
def party_level(L): return max(1,round(L if L<=9 else 9+(L-9)*.85))      # Khalamari 13, Dhoulmagus 25+, final boss 40
AREA={'m01':1,'d01':4,'s50':3,'m02':6,'t01':8,'m03':9,'s01':11,'x02':12,'s02':13,'d05':13,'m06':14,'c02':15,'s08':15,'d02':16,'s11':10,'d09':18,'m04':19,'s05':20,'d03':21,'s13':22,'c03':24,'d04':25,'m05':26,'m10':26,'r02':26,'x04':27,'s16':38,'s25':27,'x03':29,'c04':30,'m08':31,'t03':33,'m09':34,'d10':35,'s14':35,'d07':37,'m07':37,'x01':38,'m12':39,'t02':40,'t04':40,'c01':24,'x05':43,'s18':8,'s22':30,'s35':42,'s36':42,'s40':42,'s41':30,'s42':42,'d06':44,'d11':50,'d12':50,'m11':50,'r01':44}
def found(cfg,seed):
    """[(level, item)] of gear lying around: chests are mostly found, pots less so; locked ones wait for their key"""
    r=random.Random(f'find{seed}'); out=[]; f=0
    for m in ROW.finditer(cfg):
        n=m[2].decode(); t,v=int(m[3]),int(m[4]); lock=int(m[5].split(b',')[-1]); u=r.random(); f+=n.startswith('f01')
        L=AREA.get(n[:3],3+f*.42); L=max(L,{1:17,2:32}.get(lock,0))
        if t==0 and v in IT and 1<=IT[v]['cat']<=4 and u<(.8 if '-tbox-' in n else .45): out.append((L,v))
    return out
SP={}                                                  # who learns what: (level, move)
_m=D.read(*D.idx['bin_ext/magiclist3.bin']); _r=[struct.unpack_from('<3H',_m,o) for o in range(32,len(_m)-7,8) if any(_m[o:o+8])]; _w=0
for mv,L,k in _r:
    if k==0: _w+=1
    SP.setdefault((0,0,2,3)[_w],[]).append((L,mv))
def heroes(par,shelf,loot,L,boss):
    """The party that meets monsters of level L. shelf: (shop, item, price)."""
    l=party_level(L)+(L>9)*2*boss; purse=60*max(1,L)**1.5; stock=[i for k,i,c in shelf if ARRIVE.get(k,99)<=L and c<=purse and 1<=IT[i]['cat']<=4]+[i for a,i in loot if a<=L-1]; out=[]
    for c,(_,bit) in enumerate(WHO):
        if JOIN[c]>L: continue
        best=[]
        for _,w,cat in SLOTS:
            s=H(par,GEAR+16*c+2*w); best.append(max([IT[i]['power'] for i in stock if IT[i]['cat']==cat and IT[i]['who']&bit]+[IT[s]['power'] if s else 0]))
        g=lambda s:grown(PAR,c,s,l); h=Hero(hp=g(0),mp=g(1),agi=max(1,g(3)),atk=g(2)+best[0],df=g(4)+sum(best[1:]),mult=1 if l<11 else 1.2 if l<18 else 1.5 if l<26 else 1.9)
        wis=g(5); nh=na=0
        for sl,mv in SP.get(c,()):
            if sl>l: continue
            r=ACT0[0x70+80*mv:0xc0+80*mv]; e,i=r[15],r[14]
            if mv in (64,65): h.zing=mv-63; continue
            if e in (2,66) and i<124: lo,hi=struct.unpack_from('<2H',ACT0,56112+18*i); h.heal[nh]=Spell(min(lo,999) if e==2 else 999,min(hi,999) if e==2 else 999,int(r[2]>1),r[0]); nh+=1
            elif e==1 and 0<i<18: lo,hi,sp,w0,w1=struct.unpack_from('<5H',ACT0,56112+18*i); v=lo+(hi-lo)*max(0,min(1,(wis-w0)/(w1-w0))); h.att[na]=Spell(v-sp,v+sp,r[2]-1,r[0]); na+=1
        h.nh=nh; h.na=na
        if boss and l>=14: h.mult*=1.3; h.df=round(h.df*1.2)      # Oomph, tension, Buff
        out.append(h)
    return out
CLASS=[(1,1),(2,2),(3,3),(1,2),(2,3),(3,4),(4,7),(8,8)]
def tile_of(t,k):
    o=80+64*k; x=Tile(p2=t[o+3],p3=t[o+4],max=t[o+5],pw=0)
    for j in range(10):
        i=H(t,o+18+4*j); w=t[o+16+4*j]; n=t[o+17+4*j]
        if i in AT and w: x.s[j]=Slot(w,*((1,max(1,n)) if j<5 else CLASS[n&7]),IX[i])
    for j in range(4): x.pid[j]=-1
    if t[o+57]!=255 and t[o+56]: preset(t,t[o+57],x); x.pw=t[o+56]
    return x
def preset(t,g,x=None):
    x=x or Tile(pw=1)
    for j in range(4):
        i,n=H(t,0x6310+16*g+4*j),H(t,0x6312+16*g+4*j); x.pid[j]=IX[i] if i in IX else -1; x.pc[j]=max(1,n)
    return x
def monsters(p,act,own=None):
    mt=move_table(act); out=(Mon*len(ID))()
    for k,i in enumerate(ID):
        a=AT[i]; hp,mp,ag,at,df=struct.unpack_from('<5I',p,a+44); m=out[k]; m.hp,m.mp,m.agi,m.atk,m.df,m.lv,m.turns,m.regen=min(hp,65000),min(mp,9999),ag,at,df,p[a+38],p[a+116],{0:0,1:20,2:50,3:100}.get(p[a+118],0)
        for j,x in enumerate(struct.unpack_from('<6H',p,a+98)): m.mv[j]=Move(*mt.get(x,(0,0,0,0,0)))
    return out
def met(v):
    """Level an area is met at. Late in the story strong monsters join the weak ones of early areas: then the strong ones count."""
    v=sorted(v); gap=[(b-a,j) for j,(a,b) in enumerate(zip(v,v[1:])) if b-a>=7]; return S.median(v[max(gap)[1]+1:]) if gap else S.median(v)
AREAS=[]                                               # (tile, level it is met at)
for k in range(395):
    v=[P0[AT[H(T0,80+64*k+18+4*j)]+38] for j in range(10) if T0[80+64*k+16+4*j] and H(T0,80+64*k+18+4*j) in AT]
    if v and max(v)<60 and not any(P0[AT[H(T0,80+64*k+18+4*j)]+34]==6 for j in range(10) if H(T0,80+64*k+18+4*j) in AT and T0[80+64*k+16+4*j]): AREAS.append((k,met(v)))
BOSS=[(g if isinstance(g,int) else g[0],L) for t in (SOLO,MINI,TEAM) for g,L in t.items()]
def go(x,mon,hs,n,seed,share,herbs):
    arr=(Hero*4)(*hs); out=(C.c_double*8)(); LIB.fight(x,mon,arr,len(hs),n,seed,share,herbs,out); return list(out)
OLD=[(k,i,WORTH[i]*struct.unpack_from('<h',SH,0x34+32*k)[0]//100) for k in range(52) for i in struct.unpack_from('<6H',SH,0x3c+32*k) if i]
def world(p,t,act,par,shelf,cfg,seed,n):
    mon=monsters(p,act); loot=found(cfg,seed); team={}
    def T(L,b=0):
        L=max(1,round(L)); return team.setdefault((L,b),None) or team.__setitem__((L,b),heroes(par,shelf,loot,L,b)) or team[L,b]
    return [go(tile_of(t,k),mon,T(L),n,seed*1000+k+1,.35,3) for k,L in AREAS],[go(preset(t,g),mon,T(L,1),n//2,seed*1000+g+500,1,8) for g,L in BOSS]
def seed_run(a):
    s,opt,n=a
    if opt is None: return world(P0,T0,ACT0,PAR,OLD,CFG,s,n)
    pa,_=build(D,s,opt); got=dict(pa); pk=lambda x:(lambda b,o:b if len(b)>=len(o) else b+o[len(b):])(got.get(D.where(x)[0][0],b''),D.table(x)) if D.where(x)[0][0] in got else D.table(x)
    q,t,act,par,sh,cfg=(pk(x) for x in ('btl_monster_param_10.bin','tiledata_10.bin','btl_action_def_18.bin','p_paramlist6.bin','shoplist1.bin','treasurelist4.cfg'))
    shelf=[(k,b,WORTH.get(a,0)*struct.unpack_from('<h',SH,0x34+32*k)[0]//100) for k in range(52) for a,b in zip(struct.unpack_from('<6H',SH,0x3c+32*k),struct.unpack_from('<6H',sh,0x3c+32*k)) if b]
    return world(q,t,act,par,shelf,cfg,s,n)
STEPS=((0,3),(4,6),(7,10),(11,15),(16,20),(21,26),(27,33),(34,60))
def fresh():
    global D; D=Disc(SRC)                              # each worker needs its own open file
def pct(v,f): v=sorted(v); return v[min(len(v)-1,int(len(v)*f))]
def vanilla(pool,n=400,k=12):
    r=pool.map(seed_run,[(s,None,n) for s in range(k)]); return [[S.mean(x[w][j][c] for x in r) for c in range(8)] for w in (0,1) for j in range(len(r[0][w]))]
def report(pool,opt,seeds,n=200,base=None,title=''):
    base=base or vanilla(pool); A=len(AREAS); res=pool.map(seed_run,[(s,opt,n) for s in seeds]); out={}
    print(title); print(f"{'level':9}{'pressure vs original (10% / mid / 90%)':42}{'rounds (10/mid/90)':24}{'lost':>7}{'(orig)':>8}{'death':>7}{'(orig)':>8}{'worst area':>12}")
    for lab,off,keys in (('',0,[L for _,L in AREAS]),('boss ',A,[L for _,L in BOSS])):
        for lo,hi in (STEPS if not off else ((0,16),(17,28),(29,39),(40,60))):
            ix=[j for j,L in enumerate(keys) if lo<=int(L)<=hi]; W=1 if off else 0
            if not ix: continue
            v=[(r[W][j],base[off+j]) for r in res for j in ix]; pr=[(x[2]+.02)/(b[2]+.02) for x,b in v]; rd=[x[1]/b[1] for x,b in v if b[1]]; loss=[1-x[0] for x,_ in v]
            area=[S.mean((r[W][j][2]+.02)/(base[off+j][2]+.02) for j in ix) for r in res]
            out[lab+str(lo)]=(pct(pr,.5),pct(pr,.1),pct(pr,.9),pct(rd,.5),S.mean(loss))
            print(f"{lab}{lo:2}-{hi:<{6-len(lab)//2}}{pct(pr,.1):8.2f}{pct(pr,.5):8.2f}{pct(pr,.9):8.2f}{'':14}{pct(rd,.1):7.2f}{pct(rd,.5):7.2f}{pct(rd,.9):7.2f}{'':3}{100*S.mean(loss):6.1f}%{100*S.mean(1-b[0] for _,b in v):7.1f}%{100*S.mean(x[6] for x,_ in v):6.1f}%{100*S.mean(b[6] for _,b in v):7.1f}%{100*max(loss):11.0f}%")
    return out
if __name__=='__main__':
    N,F,name=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; opt=dict(PRESETS[name])
    for x in sys.argv[4:]:
        k,_,v=x.partition('='); opt[k]={str(c).lower():c for c in SETTINGS[k]}[v]
    with Pool(int(os.environ.get('JOBS',5)),fresh) as pool: report(pool,opt,range(F,F+N),title=' '.join(sys.argv[1:]))
