#!/usr/bin/env python3
"""Dragon Quest VIII (PS2, US SLUS-21207) randomizer: starting gear, world loot, shops, monsters, drops, bosses.

Never writes to the source ISO: it is opened read-only and copied. For the window, run dq8rando_gui.py.
  python3 dq8rando.py                            new random seed, Peak Randomization
  python3 dq8rando.py --seed 1234 --preset chaos repeat a seed; presets are balance, peak, chaos, luck
  python3 dq8rando.py --set shops=off metals=false   change single settings (see --help)
"""
import argparse, hashlib, math, os, random, re, shutil, struct, sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'tools'))
from hd6 import HD6
ROMS=os.path.expanduser('~/retrodeck/roms/ps2'); SRC=os.path.join(ROMS,'Dragon Quest VIII - Journey of the Cursed King.iso')
SIZE=4180148224; DATA=0x8a90e000; INDEX=(0x439000,188732)      # ISO size; DATA.DAT and DATA.HD6 in the ISO
CLEAN='286fbe51dbe9e1623c835810b0ef1bf77ebaa007b4f4fd79611805bb7075f331'   # fingerprint() of an untouched disc
WHO=[('Hero',1),('Yangus',2),('Jessica',4),('Angelo',8)]
SLOTS=[('weapon',1,1),('body',2,2),('shield',3,3),('head',4,4)]   # name, u16 index in gear record, item category
GEAR=0xB20                                             # 4 x 16-byte records in p_paramlist6.bin; accessories left alone

# ---- settings. The first value listed is the most careful one.
SETTINGS={
 'gear':('off','balanced','random','none'), 'gear_cursed':(False,True), 'gear_fill':(False,True), 'gear_resale':(True,False),
 'loot':('off','similar','shuffle','chaos'),
 'shops':('off','similar','random','chaos'), 'shops_cursed':(False,True), 'shop_basics':(True,False),
 'monsters':('off','similar','random'), 'strength':('area','wild','original'), 'difficulty':tuple(range(11)), 'danger':(False,True), 'metals':(False,True), 'mimics':(False,True), 'infamous':('off','asis','fitted'),
 'drops':('off','similar','shuffle','chaos'),
 'bosses':('off','similar','random'), 'boss_strength':('story','wild','original'), 'finale':('off','bosses','anyone'),
 'prizes':('off','similar','shuffle','random'), 'alchemy':('off','similar','shuffle','random'), 'inns':(False,True),
 'folk':('off','people','anyone'), 'doors':('off','similar','random'), 'music':(False,True), 'sizes':('off','monsters','people','both'), 'tricks':(False,True), 'arena':(False,True), 'twins':(False,True), 'colours':('off','monsters'), 'skills':('off','order','mixed'), 'spells':('off','levels','swap'),
 'zones':(False,True), 'keys':(False,True), 'party':(False,True), 'growth':(False,True), 'prices':(False,True), 'rewards':(False,True)}      # new in 1.4
PRESETS={
 'balance':dict(gear='balanced',gear_cursed=False,gear_fill=False,gear_resale=True,loot='similar',shops='similar',shops_cursed=False,shop_basics=True,monsters='similar',strength='area',difficulty=5,danger=False,metals=False,mimics=False,infamous='asis',drops='similar',bosses='similar',boss_strength='story',finale='off',prizes='similar',alchemy='similar',inns=False,folk='off',doors='off',music=False,sizes='off',tricks=False,arena=False,twins=False,colours='off',skills='off',spells='off'),
 'peak':dict(gear='random',gear_cursed=False,gear_fill=False,gear_resale=True,loot='shuffle',shops='random',shops_cursed=False,shop_basics=True,monsters='random',strength='area',difficulty=5,danger=False,metals=True,mimics=True,infamous='asis',drops='shuffle',bosses='random',boss_strength='story',finale='bosses',prizes='random',alchemy='shuffle',inns=False,folk='off',doors='off',music=False,sizes='off',tricks=False,arena=True,twins=False,colours='off',skills='off',spells='off'),
 'chaos':dict(gear='random',gear_cursed=True,gear_fill=True,gear_resale=False,loot='chaos',shops='chaos',shops_cursed=True,shop_basics=True,monsters='random',strength='wild',difficulty=6,danger=False,metals=True,mimics=True,infamous='asis',drops='chaos',bosses='random',boss_strength='wild',finale='anyone',prizes='random',alchemy='random',inns=True,folk='anyone',doors='random',music=True,sizes='both',tricks=True,arena=True,twins=True,colours='off',skills='mixed',spells='swap'),
 'luck':dict(gear='none',gear_cursed=True,gear_fill=False,gear_resale=False,loot='chaos',shops='chaos',shops_cursed=True,shop_basics=False,monsters='random',strength='original',difficulty=0,danger=False,metals=True,mimics=True,infamous='asis',drops='chaos',bosses='random',boss_strength='original',finale='anyone',prizes='random',alchemy='random',inns=True,folk='anyone',doors='random',music=True,sizes='both',tricks=True,arena=True,twins=True,colours='off',skills='order',spells='swap',zones=True,keys=True,party=True,growth=True,prices=True,rewards=True)}
NEW=('zones','keys','party','growth','prices','rewards')      # off in every older preset
for _p in PRESETS.values():
    for _k in NEW: _p.setdefault(_k,False)
TITLES={'balance':'Full Balance','peak':'Peak Randomization','chaos':'Utter Chaos','luck':'Good Luck','custom':'Custom'}
def preset_of(opt): return next((k for k,v in PRESETS.items() if v==opt),'custom')
CURSED={'Double-edged Sword','Demon Whip','Zombie Mail','Ruinous Shield',"Thanatos' Shield","Hades' Helm",'Skull Helm','Skull Ring',"Devil's Tail"}
def neighbours(keys,value,rng,reach):
    """Shuffle where everything moves only a little up or down in value."""
    order=sorted(keys,key=lambda k:(value(k),rng.random())); at=sorted(range(len(order)),key=lambda k:k+rng.uniform(-reach,reach))
    return {order[k]:order[j] for k,j in enumerate(at)}

class Disc:
    """Finds tables in the ISO. where(name) gives every copy: loose file and bin_ext2.pak member."""
    def __init__(s,path,base=None):
        s.f=open(path,'rb')
        try: s.load()
        except BaseException: s.f.close(); raise
    def load(s):
        s.idx={n.lower():(DATA+o*2048,z) for n,o,z in HD6(s.read(*INDEX)).files if n}
        s.pak={}
        for pak in ('bin/bin_ext2.pak','chara/battle.pac'):          # battle.pac holds the encounter map the game really uses
            o,z=s.idx[pak]; d=s.read(o,z); p=0
            while p+80<=z and d[p]:
                h,l,n=struct.unpack_from('<III',d,p+64); name=d[p:p+64].split(b'\0')[0].decode('latin1').lower()
                if pak=='bin/bin_ext2.pak' or name=='tiledata_10.bin': s.pak.setdefault(name,[]).append((o+p+h,l))
                if n<=0: break
                p+=n
        assert len(s.where('tiledata_10.bin'))==2
    def read(s,o,z): s.f.seek(o); return s.f.read(z)
    def where(s,name): return s.pak.get(name,[])+[s.idx[d+name] for d in ('bin_ext/','btl/') if d+name in s.idx]
    def table(s,name):
        c=[s.read(o,z) for o,z in s.where(name)]; n=min(map(len,c))
        if any(x[:n]!=c[0][:n] for x in c): sys.exit(f'{name}: copies differ, this is not a clean disc')
        return c[0]

def load_items(disc):
    o,z=disc.idx['bin_ext/itemstr1_1.lst']; names={int(a):b.replace('<:U>','Ü') for a,b in re.findall(r'NAME (\d+),"([^"]*)"',disc.read(o,z).decode('latin1'))}
    d=disc.table('itemdat2.bin'); it={}
    for k in range(struct.unpack_from('<I',d)[0]):
        r=d[0x30+48*k:0x60+48*k]; i=struct.unpack_from('<H',r,16)[0]
        it[i]=dict(name=names[i],cat=r[18],who=r[28],power=r[32] if r[18]==1 else r[33])
    return it

def roll_gear(items,param,rng,mode,cursed=True,fill=False):
    """mode 'fit': only what its owner can no longer wear, because the heroes traded weapons, makes way for something like it"""
    new=bytearray(param); log=[]
    for c,(who,bit) in enumerate(WHO):
        rec=GEAR+16*c
        for slot,w,cat in SLOTS:
            old=struct.unpack_from('<H',param,rec+2*w)[0]
            if mode=='none':
                if old: struct.pack_into('<H',new,rec+2*w,0); log.append(f"{who:8}{slot:7}{items[old]['name']:22} -> nothing")
                continue
            if not old and not fill: continue          # empty slots stay empty
            if old and (items[old]['cat']!=cat or not items[old].get('who0',items[old]['who'])&bit): sys.exit('gear table is not laid out as expected')
            if mode=='fit' and items[old]['who']&bit: continue
            pool=sorted(i for i,x in items.items() if x['cat']==cat and x['who']&bit and i!=old)   # always a change
            pool=[i for i in pool if cursed or items[i]['name'] not in CURSED]
            if not pool: struct.pack_into('<H',new,rec+2*w,0); log.append(f"{who:8}{slot:7}{items[old]['name'] if old else '':22} -> nothing"); continue
            if mode in ('balanced','fit'):             # about as good as the original, never far better
                pool=sorted(pool,key=lambda i:(abs(items[i]['power']-items[old]['power']),i))[:max(4,sum(abs(items[i]['power']-items[old]['power'])<=8 for i in pool))]
            wt=[1/(items[i]['power']+5) if mode in ('balanced','fit') else 1 for i in pool]
            pick=rng.choices(pool,wt)[0]; struct.pack_into('<H',new,rec+2*w,pick)
            log.append(f"{who:8}{slot:7}{items[old]['name']:22} -> {items[pick]['name']} ({items[pick]['power']})")
    return bytes(new),log

def cap_gear_resale(old,new,itemdat):
    """A starting item sells for no more than the item it replaced did."""
    dat=bytearray(itemdat); at={struct.unpack_from('<H',dat,0x40+48*k)[0]:0x40+48*k+0x2c for k in range(struct.unpack_from('<I',dat)[0])}
    for c in range(4):
        for _,w,_ in SLOTS:
            o=GEAR+16*c+2*w; a,b=struct.unpack_from('<H',old,o)[0],struct.unpack_from('<H',new,o)[0]
            if a: struct.pack_into('<I',dat,at[b],min(struct.unpack_from('<I',dat,at[b])[0],struct.unpack_from('<I',itemdat,at[a])[0]))
    return bytes(dat)

def write_iso(src,out,patches,progress=None):
    """Copies the original, patches the copy, reads every patch back. The original is only ever opened for reading."""
    if os.path.exists(out): sys.exit(f'{out} already exists, not overwriting')
    tmp=out+'.part'
    if os.path.realpath(src) in (os.path.realpath(out),os.path.realpath(tmp)): sys.exit('refusing to write to the original')
    if shutil.disk_usage(os.path.dirname(out) or '.').free<SIZE+(1<<28): sys.exit('Not enough free space there: a randomized game needs about 4.5 GB. Deleting older randomized games makes room.')
    try:
        with open(src,'rb') as f, open(tmp,'wb') as g:
            done=0
            while b:=f.read(1<<24):
                g.write(b); done+=len(b)
                if done&0xfffffff==0: g.flush(); os.fsync(g.fileno())      # every 256 MB, so the progress shown is real
                if progress: progress(done/SIZE*.97)
            for o,b in patches: g.seek(o); g.write(b)
            g.flush(); os.fsync(g.fileno())
        if progress: progress(.98)
        if os.path.getsize(tmp)!=SIZE: sys.exit('the copy came out the wrong size')
        with open(tmp,'rb') as f:
            want=[(o,bytes(b)) for o,b in patches]
            for o,b in want:
                f.seek(o)
                if f.read(len(b))!=b: sys.exit('the copy did not verify')
        os.rename(tmp,out)
    except BaseException:
        if os.path.exists(tmp): os.remove(tmp)
        raise
    if progress: progress(1.0)

# ---------------------------------------------------------------- world loot
ROW=re.compile(rb'(TREASURE\s+"([^"]*)",)(-?\d+),(-?\d+)((?:,-?\d+){6});')
FIXED={294,344,357,358,360}      # Magic Key, Venus' Tear, Illuminated Sea Chart, Nook Grass, Darktree Leaf
MEDAL=291; IRON_NAIL=303                    # Thief's Key ingredient: never behind a lock
def roll_loot(cfg,rng,mode='shuffle',items=None,worth=None):
    """Shuffle every filled spot. Empty spots stay empty; total file length cannot change."""
    rows=[]; assert len(ROW.findall(cfg))==969
    for m in ROW.finditer(cfg):
        name=m[2].decode(); t,v=int(m[3]),int(m[4]); lock=int(m[5].split(b',')[-1])
        kind='field' if name.startswith('f01') else 'chest' if '-tbox-' in name else 'pot'
        if (t in(0,1,2,3) and not(t==0 and v<=0)) and not(t==0 and v in FIXED): rows.append((m,name,kind,lock,(t,v)))
    ok=lambda r,p: {2:r[2]=='chest',3:r[2]!='pot'}.get(p[0],True) and not(p==(0,IRON_NAIL) and r[3]!=0)
    # place the restricted prizes first, then everything else anywhere
    prizes=[r[4] for r in rows]; rng.shuffle(prizes); prizes.sort(key=lambda p:0 if p[0]==2 else 1 if p[0]==3 else 2 if p==(0,IRON_NAIL) else 3)
    free=list(range(len(rows))); rng.shuffle(free); got={}
    for p in prizes:
        i=next(k for k in free if ok(rows[k],p)); free.remove(i); got[i]=p
    if mode=='similar':                                # prizes trade places only with prizes worth about the same; mimics and maps trade among themselves
        val=lambda i:rows[i][4][1] if rows[i][4][0]==1 else worth(rows[i][4][1]); got={}
        for test in (lambda r:r[4][0]==2,lambda r:r[4][0]==3,lambda r:r[4][0]<2 and r[4]!=(0,IRON_NAIL)):
            ks=[i for i,r in enumerate(rows) if test(r)]
            if len({rows[i][4] for i in ks})>1: got.update((a,rows[b][4]) for a,b in neighbours(ks,val,rng,max(2,len(ks)//14)).items())
        got={i:got.get(i,r[4]) for i,r in enumerate(rows)}
    if mode=='chaos':                                  # brand new prizes, from every item there is; medals and nails stay in the mix
        pool=sorted(i for i,x in items.items() if 1<=x['cat']<=7 and i not in NOT_SOLD|FIXED|{IRON_NAIL} and not (x['cat']==7 and i not in {p[1] for p in prizes if p[0]==0}))
        ks=[i for i,p in got.items() if p[0]==0 and p[1] not in (IRON_NAIL,MEDAL)]; size=sum(len(str(got[i][1])) for i in ks)
        for i in ks: got[i]=(0,rng.choice(pool))
        while (n:=sum(len(str(got[i][1])) for i in ks))!=size:       # the file may not change length
            i=rng.choice(ks); v=rng.choice(pool)
            if (len(str(v))-len(str(got[i][1])))*(size-n)>0 and abs(size-n-(len(str(v))-len(str(got[i][1]))))<abs(size-n): got[i]=(0,v)
    out=bytearray(); pos=0
    for i,r in enumerate(rows):
        m=r[0]; out+=cfg[pos:m.start()]+m[1]+b'%d,%d'%got[i]+m[5]+b';'; pos=m.end()
    out+=cfg[pos:]; assert len(out)==len(cfg)
    return bytes(out),[(r[1],r[3],r[4],got[i]) for i,r in enumerate(rows)]

def spread_empty(cfg,rng):
    """Pots, barrels, cupboards and bags that are empty in the original trade places with full ones: as many stay empty as before, only not the same ones. Chests and things on the ground never turn up empty."""
    pots=[m for m in ROW.finditer(cfg) if b'-tbox-' not in m[2] and not m[2].startswith(b'f01')]; void=lambda m:int(m[3])<=0 and int(m[4])<=0
    bare=[m for m in pots if void(m)]; full=[m for m in pots if not void(m) and not(int(m[3])==0 and int(m[4]) in FIXED|{IRON_NAIL})]
    pick=set(m[2] for m in rng.sample(bare+full,len(bare))); gets=[m for m in bare if m[2] not in pick]; gives=[m for m in full if m[2] in pick]; rng.shuffle(gives); assert len(gets)==len(gives)
    swap={}
    for a,b in zip(gets,gives): swap[a[2]]=(b[3],b[4]); swap[b[2]]=(a[3],a[4])
    return ROW.sub(lambda m:m[1]+b'%s,%s'%swap.get(m[2],(m[3],m[4]))+m[5]+b';',cfg)

# ---------------------------------------------------------------- key items
KEYS={342:((3,2),'map/m06/m06.stb',(0x47824,)),344:((5,4),'d03-tbox-1',()),351:((10,14),'map/c03/c03i13.stb',(0x4808c,0x4850c)),353:((12,3),'map/m08/m08i13.stb',(0x4659c,)),294:((14,0),'c01i02-tbox-2',())}
      # item: (the step of the story that asks for it, where it is, instructions of the script that hand it over)
SITES={'m01i01-tbox-2':(1,0),'m01i10-tbox-1':(1,0),'d01-tbox-1':(1,5),'d01-tbox-2':(1,5),'d01-tbox-3':(1,5),'d01-tbox-4':(1,5),'t01i03-tbox-1':(2,4),'t01i08-tbox-1':(2,4),'t01-tbox-1':(2,4),'d02-tbox-1':(4,2),'d02i01-tbox-1':(4,2),'d02i02-tbox-1':(4,2),
 'm04i13-tbox-1':(5,0),'m04i13-tbox-2':(5,0),'d03-tbox-3':(5,4),'d03-tbox-5':(5,4),'c01-tbox-1':(6,1),'d06-tbox-1':(7,4),'c03i10-tbox-3':(10,1),'t03-tbox-1':(12,1)}      # unlocked chests that stay in reach for good, and the step they can be reached from
def roll_keys(disc,cfg,items,rng,moved=()):
    """Hides the keys of the story in chests that can be reached before the story asks for them. Only the key itself is ever left with the scene that hands one over: a scene can be missed, a chest cannot.
    Returns the chest list, patches for the scripts, and the log."""
    row={m[2].decode():m for m in ROW.finditer(cfg)}; now={n:(int(m[3]),int(m[4])) for n,m in row.items()}; new=dict(now); patches=[]; log=[]
    assert all(now[w]==(0,k) for k,(_,w,_) in KEYS.items() if '-tbox-' in w)
    free=[s for s in SITES if s.split('-')[0] not in moved and s in now]; order=list(KEYS); rng.shuffle(order); order.sort(key=lambda k:sum(SITES[s]<=KEYS[k][0] for s in free)); take={}
    pots=[n for n,(t,v) in now.items() if t==0 and v>99 and v not in FIXED and v in items and '-tbox-' not in n and not n.startswith('f01')]; rng.shuffle(pots)
    for k in order:
        by,home,at=KEYS[k]; can=[s for s in free if SITES[s]<=by and s not in take.values() and (not at or new[s][0] in (0,1) and new[s]!=(0,IRON_NAIL))]
        if not can or rng.random()<1/(len(can)+1): log.append((k,home,home)); continue
        s=rng.choice(can); take[k]=s; was=new[s]; new[s]=(0,k); log.append((k,home,s))
        if not at: new[home]=was; continue
        p=pots.pop(); gift=new[p][1]; new[p]=was               # the script gets the item of a pot, the pot what was in the chest: the list keeps its length
        o,z=disc.idx[home]
        for i in at:
            assert disc.read(o+i,12)==struct.pack('<3I',3,1,k); patches.append((o+i+8,struct.pack('<I',gift)))
        log.append((gift,p,home))
    out=bytearray(); pos=0
    for n,m in row.items(): out+=cfg[pos:m.start()]+m[1]+b'%d,%d'%new[n]+m[5]+b';'; pos=m.end()
    out+=cfg[pos:]; assert len(out)==len(cfg)
    return bytes(out),patches,log

# ---------------------------------------------------------------- shops
SHOP_BIN=0x8a8f8800; OVL=0x461c80; PRICE_FN=0x462640; PRICE_LEN=80
OLD_FN=bytes.fromhex('f0ffbd272d2800000000bfff')    # first instructions, to be sure we patch the right thing
def price_code():
    """Shop price = value stored in the shop record for that slot, instead of the item's own price.
    Record: +4 percent, +12 six items, prices in the unused fields +6,+8,+10 and +26,+28,+30."""
    V0,V1,A0,A1,A2,A3,T0,RA=2,3,4,5,6,7,8,31
    I=lambda op,rs,rt,im:op<<26|rs<<21|rt<<16|im&0xffff
    R=lambda rs,rt,rd,fn:rs<<21|rt<<16|rd<<11|fn
    c=[I(15,0,V1,0x41),            # lui   v1,0x41
       I(35,V1,V1,0x5b64),         # lw    v1,0x5b64(v1)   current shop record
       I(9,0,A1,0),                # li    a1,0            slot*2
       R(V1,A1,A2,0x21),           # loop: addu a2,v1,a1
       I(33,A2,A3,12),             # lh    a3,12(a2)
       I(4,A3,A0,8),               # beq   a3,a0,found
       I(10,A1,T0,10),             # slti  t0,a1,10
       0,                          # nop (keeps the loop above the R5900 short-loop bug)
       I(5,T0,0,-6),               # bnez  t0,loop
       I(9,A1,A1,2),               # addiu a1,a1,2
       I(9,0,A1,0),                # not stocked: normal price
       2<<26|0x24c4c0>>2,          # j     itemPrice
       I(9,0,A2,0),
       0,
       I(10,A1,T0,6),              # found: slti t0,a1,6
       I(20,T0,0,1),               # beql  t0,zero,+1
       I(9,A2,A2,14),              #   addiu a2,a2,14      slots 4-6
       I(37,A2,V0,6),              # lhu   v0,6(a2)
       R(RA,0,0,8),                # jr    ra
       0]
    assert len(c)*4==PRICE_LEN; return struct.pack('<20I',*c)
HERB,KNIFE=261,30
NOT_SOLD={291,293,294,295,296,301,302,358,382,383,384}|set(range(284,291))|{342,361,363}   # + Templar and Argon rings
HEALING={261:10,264:8,276:7,270:5,269:4,268:4,271:3,265:2,272:2}      # restores HP -> how often; the strongest are rare finds
OUTDOORS=(0,2)                              # Farebury's item stall and armour stall stand in the open
HOLY=278                                    # the only repellent a shop can sell
def roll_shops(items,table,itemdat,rng,mode='random',cursed=True,basics=True,dice=None,arm=None):
    """Gear slots get random gear, item slots get random items. Price stays with the slot, unless there are dice for that too: then it is anything from 5 to 20000 gold."""
    n=struct.unpack_from('<I',itemdat)[0]; at={struct.unpack_from('<H',itemdat,0x40+48*k)[0]:0x40+48*k for k in range(n)}
    price=lambda i:struct.unpack_from('<I',itemdat,at[i]+4)[0]
    gear=sorted(i for i,x in items.items() if 1<=x['cat']<=5 and i not in NOT_SOLD); goods=sorted(i for i,x in items.items() if x['cat']==6 and i not in NOT_SOLD)
    if not cursed: gear=[i for i in gear if items[i]['name'] not in CURSED]
    new=bytearray(table); dat=bytearray(itemdat); log=[]; low={}; done={}; stocks={}; paid={}
    def options(i,taken):
        x=[x for x in (gear+goods if mode=='chaos' else gear if items[i]['cat']<=5 else goods) if x not in taken]
        return sorted(x,key=lambda j:(abs(math.log(max(1,price(j))/price(i))),j))[:12] if mode=='similar' else x
    for k in range(52):
        o=0x30+32*k; stock=[i for i in struct.unpack_from('<6H',table,o+12) if i]
        if any(table[o+6:o+12]) or any(table[o+24:o+32]): sys.exit('shop table is not laid out as expected')
        if mode=='off': picks=stock
        elif k==40 and table[o+2:o+32]==table[o-30:o]: picks=done[39]     # same shop, before and after an event
        else:
            picks=[]
            for i in stock:
                pin=(k==0 and i==HERB) or i==KNIFE or (basics and i==HOLY)       # healing in the first town; Thief's Key ingredient; repellent
                if basics and i==HERB and k:             # this shelf always sells something that heals
                    ok=[h for h in HEALING if h not in picks+stock or h==HERB]; picks.append(rng.choices(ok,[HEALING[h] for h in ok])[0])
                else: picks.append(i if pin else rng.choice([x for x in options(i,picks+stock) if not basics or x not in HEALING or HERB not in stock]))
        done[k]=picks; stocks[k]=stock
    if arm:                                              # nobody starts with a weapon: the two stalls outdoors in Farebury (the weapon shop's door may lead elsewhere) sell one for each hero who begins the journey
        fits=lambda i,bit:items[i]['cat']==1 and items[i]['who']&bit; spots=[(k,s) for k in OUTDOORS for s,i in enumerate(stocks[k]) if (k,i)!=(0,HERB)]
        for bit in (1,2):
            if any(fits(i,bit) for k in OUTDOORS for i in done[k]): continue
            k,s=arm.choice([(k,s) for k,s in spots if not any(fits(done[k][s],b) for b in (1,2))]); done[k][s]=arm.choice([i for i in gear if fits(i,bit) and i not in done[k]])
    for k in range(52):
        o=0x30+32*k; stock=stocks[k]; picks=done[k]; pct=struct.unpack_from('<h',table,o+4)[0]
        for s,(i,p) in enumerate(zip(stock,picks)):
            cost=price(i)*pct//100
            if dice: cost=paid.setdefault((39 if k==40 and picks==done.get(39) else k,s),round(10**dice.uniform(.7,4.3)))
            assert 0<cost<65536
            struct.pack_into('<H',new,o+12+2*s,p); struct.pack_into('<H',new,o+6+2*s+(14 if s>=3 else 0),cost)
            low[p]=min(cost,low.get(p,cost)); log.append((k,i,p,cost))
    for i,c in low.items():                              # no buying cheap and selling high
        so=at[i]+0x2c; struct.pack_into('<I',dat,so,min(struct.unpack_from('<I',dat,so)[0],c//2))
    return bytes(new),bytes(dat),log

# ---------------------------------------------------------------- casino, mini medals, alchemy, inns
def nearby(pool,i,worth,n=12): return sorted((x for x in pool if x!=i),key=lambda x:(abs(math.log(max(1,worth(x))/max(1,worth(i)))),x))[:n]
def for_sale(items,cursed=True): return sorted(i for i,x in items.items() if 1<=x['cat']<=6 and i not in NOT_SOLD and (cursed or x['name'] not in CURSED))
def roll_prizes(items,casino,medals,worth,rng,mode,cursed=True):
    """What the two casino counters and Princess Minnie give. Every prize keeps its place's cost in tokens or medals.
    casino: 2 x 80 bytes from 0x30 (u32 counter, u32 count, 8 unused, then item and tokens as u32); medals: 11 x (u16 medals, u16 item) from 0x30."""
    C,M=bytearray(casino),bytearray(medals); at=[(C,'<I',0x40+80*c+8*k,struct.unpack_from('<I',casino,0x44+80*c+8*k)[0]) for c in range(2) for k in range(struct.unpack_from('<I',casino,0x34+80*c)[0])]
    at+=[(M,'<H',0x32+4*k,struct.unpack_from('<H',medals,0x30+4*k)[0]) for k in range(struct.unpack_from('<I',medals)[0])]
    if len(at)!=23: sys.exit('prize tables are not laid out as expected')
    old=[struct.unpack_from(f,b,o)[0] for b,f,o,_ in at]; pool=for_sale(items,cursed); new=[]
    if mode=='shuffle': new=old[:]; rng.shuffle(new)
    else:
        for i in old: new.append(rng.choice([x for x in (nearby(pool,i,worth) if mode=='similar' else pool) if x not in new]))
    for (b,f,o,_),x in zip(at,new): struct.pack_into(f,b,o,x)
    return bytes(C),bytes(M),[('casino' if b is C else 'medals',cost,a,x) for (b,_,_,cost),a,x in zip(at,old,new)]
RECIPES=184; TOKEN=20                       # gold per casino token
def recipes(table): return [struct.unpack_from('<4H',table,0x24+40*k) for k in range(RECIPES)]     # (result, up to three ingredients)
def roll_alchemy(items,table,worth,rng,mode,cursed=True):
    """What comes out of the pot. The ingredients of every recipe stay, and recipes with the same result keep sharing one."""
    new=bytearray(table); R=recipes(table); old=sorted({r[0] for r in R}-NOT_SOLD); need={i:{x for r in R if r[0]==i for x in r[1:]} for i in old}; pool=for_sale(items,cursed)
    for _ in range(500):                                 # nothing may be made out of itself
        if mode=='shuffle': z=old[:]; rng.shuffle(z); to=dict(zip(old,z))
        elif mode=='similar': to=neighbours(old,worth,rng,8)
        else: to=dict(zip(old,rng.sample(pool,len(old))))
        bad=[i for i in old if to[i] in need[i]]
        if mode=='random':
            for i in bad: to[i]=rng.choice([x for x in pool if x not in need[i] and x not in to.values()])
            bad=[]
        if not bad: break
        for i in bad:                                    # trade the few that do not fit with someone else
            j=rng.choice([j for j in (old if mode=='shuffle' else sorted(old,key=lambda j:abs(worth(to[j])-worth(to[i])))[:25]) if j!=i]); to[i],to[j]=to[j],to[i]
        if not any(to[i] in need[i] for i in old): break
    else: sys.exit('no fitting recipes found')
    to.update({r[0]:r[0] for r in R if r[0] in NOT_SOLD})        # the Thief's Key can always be made the way the game tells it
    for k,r in enumerate(R): struct.pack_into('<H',new,0x24+40*k,to[r[0]])
    return bytes(new),[(r[0],[x for x in r[1:] if x],to[r[0]]) for r in R]
def cap_resale(itemdat,cost):
    """Nothing that can be had for a price sells for more than cost says."""
    dat=bytearray(itemdat)
    for k in range(struct.unpack_from('<I',dat)[0]):
        o=0x40+48*k; i,=struct.unpack_from('<H',dat,o)
        if i in cost: struct.pack_into('<I',dat,o+0x2c,min(struct.unpack_from('<I',dat,o+0x2c)[0],max(1,int(cost[i]))))
    return bytes(dat)
def pot_costs(table,shelves):
    """What the pot's results cost when everything that goes in comes from shops: {item: gold}."""
    cost={}; out={}
    for _,i,c in shelves: cost[i]=min(c,cost.get(i,c))
    for _ in range(8):
        for r in recipes(table):
            z=[x for x in r[1:] if x]
            if all(x in cost for x in z) and (c:=sum(cost[x] for x in z))<cost.get(r[0],1<<30): cost[r[0]]=out[r[0]]=c
    return out
def roll_inns(table,rng,wild=False):
    """Every inn asks for something between a third of and three times its price; or, wild, for anything from 1 to 3000 gold."""
    new=bytearray(table); log=[]
    for k in range(struct.unpack_from('<I',table)[0]):
        o=0x30+8*k; i,p=struct.unpack_from('<2H',table,o); q=0 if not p else round(10**rng.uniform(0,3.5)) if wild else max(1,round(p*3**rng.uniform(-1,1))); struct.pack_into('<H',new,o+2,q); log.append((i,p,q))
    return bytes(new),log

# ---------------------------------------------------------------- skills and spells
TREES={1:(0,'Swords'),2:(0,'Spears'),3:(0,'Boomerangs'),4:(0,'Fisticuffs'),6:(0,'Courage'),263:(1,'Axes'),264:(1,'Clubs'),265:(1,'Scythes'),260:(1,'Fisticuffs'),266:(1,'Humanity'),
 523:(2,'Knives'),524:(2,'Whips'),525:(2,'Staves'),516:(2,'Fisticuffs'),526:(2,'Sex Appeal'),769:(3,'Swords'),783:(3,'Bows'),781:(3,'Staves'),772:(3,'Fisticuffs'),784:(3,'Charisma')}
def action_names(disc):
    """{number: name}: moves, and from 2001 the bonuses of the skill trees"""
    return {int(a)+add:b.strip() for f,add in (('action_name_1.txt',0),('skill_info_1.txt',2000)) for a,b in re.findall(r'@(\d+)//[^\n]*\n([^\n@]*)',disc.table(f).decode('cp932','replace')) if a!='0'}
def roll_skills(table,rng,mode):
    """The points a step costs stay; what the steps give is mixed. Records of 8 bytes from 0x10: u16 tree, u8 step, u8 points, u16 reward, 2 bytes of numbers.
    At 0x810 come pairs (better, what it replaces): the better one always stays behind the other."""
    n,m=struct.unpack_from('<2I',table); new=bytearray(table); rec=[(0x10+8*k,)+struct.unpack_from('<HBBH2s',table,0x10+8*k) for k in range(n)]
    pairs=[p for p in struct.iter_unpack('<2H',table[0x810:0x810+4*m]) if all(p)]
    slots=[r for r in rec if r[3]<127]; assert {r[1] for r in slots}==set(TREES)
    chained={x for p in pairs for x in p}; give={}
    for c in range(4):
        trees=[t for t in TREES if TREES[t][0]==c]; mine={t:[r for r in slots if r[1]==t] for t in trees}; loose=[]
        if mode=='mixed':                                # moves without a better version can end up in any tree of the same hero
            loose=[(r[4],r[5]) for t in trees for r in mine[t] if r[4] not in chained]; rng.shuffle(loose)
        for t in trees:
            z=[(r[4],r[5]) if r[4] in chained or mode!='mixed' else loose.pop() for r in mine[t]]; rng.shuffle(z); a={x[0] for x in z}; late=dict.fromkeys(a,0); line={x:x for x in a}
            here=[p for p in pairs if set(p)<=a]
            for _ in here:                               # how many come before it, and which line of upgrades it belongs to
                for hi,lo in here: late[hi]=max(late[hi],late[lo]+1); line[hi]=line[lo]=min(line[hi],line[lo])
            for q in set(line.values()):
                k=[k for k,x in enumerate(z) if line[x[0]]==q]
                for k,x in zip(k,sorted((z[k] for k in k),key=lambda x:late[x[0]])): z[k]=x
            for r,x in zip(sorted(mine[t],key=lambda r:r[3]),z): give[r[0]]=x
    for o,(a,num) in give.items(): struct.pack_into('<H2s',new,o+4,a,num)
    return bytes(new),[(r[1],r[3],r[4],give[r[0]][0]) for r in slots]
CASTERS=(0,2,3); HEAL=(53,56)               # who learns spells by level; the two healing spells for one hero that the early game counts on
def roll_spells(magic,param,tree,rng,mode):
    """Three lists of 32 x (u16 spell, u16 level, u16 place in the list, u16 0) from 0x20. Levels from 64 up mean 'learned in the story': never touched.
    The menus list the spells a hero can have, so a spell that moves is added there: 32 for battle, 16 for the field, from 0xb60, 0x90 bytes per hero."""
    new,par=bytearray(magic),bytearray(param); old=[[struct.unpack_from('<2H',magic,0x20+256*c+8*k) for k in range(32)] for c in range(3)]; log=[]
    mine=[[(k,mv,L) for k,(mv,L) in enumerate(o) if mv and L<64] for o in old]; field={mv for c in range(4) for mv in struct.unpack_from('<16H',param,0xbd0+0x90*c) if mv not in (0,65535)}
    for _ in range(2000):
        if mode=='levels': deal=[rng.sample([mv for _,mv,_ in m],len(m)) for m in mine]
        else:
            z=[mv for m in mine for _,mv,_ in m]; rng.shuffle(z); deal=[[z.pop() for _ in m] for m in mine]
        story=[{mv for mv,L in o if mv and L>=64} for o in old]
        if any(len(set(x))<len(x) or set(x)&s for x,s in zip(deal,story)): continue
        early=[(L,mv) for m,x,late in zip(mine,deal,(0,99,99)) for (_,_,L),mv in zip(m,x) if L+late<=10]      # the Hero can heal by level 10
        if any(mv in HEAL for _,mv in early): break
    else: sys.exit('no fitting spells found')
    for c,(m,x) in enumerate(zip(mine,deal)):
        who=CASTERS[c]; o=0xb60+0x90*who; gone={mv for _,mv,_ in m}-set(x)-{struct.unpack_from('<H',tree,0x14+8*k)[0] for k in range(struct.unpack_from('<I',tree)[0]) if TREES[struct.unpack_from('<H',tree,0x10+8*k)[0]][0]==who}
        bat=[v for v in struct.unpack_from('<32H',param,o) if v and v not in gone]; fl=[v for v in struct.unpack_from('<16H',param,o+0x70) if v not in (0,65535) and v not in gone]
        for (k,was,L),mv in zip(m,x): struct.pack_into('<H',new,0x20+256*c+8*k,mv); log.append((who,L,was,mv))
        bat+=[v for v in x if v not in bat and not (v in field and v not in BATTLE_SPELLS)]; fl+=[v for v in x if v in field and v not in fl]
        assert len(bat)<=32 and len(fl)<=16
        struct.pack_into('<32H',par,o,*bat+[0]*(32-len(bat))); struct.pack_into('<16H',par,o+0x70,*(fl+[0]*(9-len(fl))+[65535]*16)[:16])
    return bytes(new),bytes(par),log
BATTLE_SPELLS=frozenset((53,56,59,62,64,65,67,68))     # field spells that can be cast in battle too

# ---------------------------------------------------------------- monsters
# btl_monster_param record (128 bytes from 0x50): +32 id, +34 family, +38 level, +44 HP MP agility attack defence exp gold,
# +72 two drops, +76 two drop rates, +98 six moves, +116 extra turns, +118 HP recovery, +122 encounter id
METALS={151,108,181}
AREA_MONSTERS={359,360,361,362,375}         # Jum, Mum, Boh, Boe act as a team; slime that merges into a king slime
HOUNDS=421                                  # hellhound waves (preset groups 47-51, up to 8 at once): join the roaming monsters
CHESTS=(101,102,103)                        # preset groups fought when a chest is a mimic
RUNAWAY={176,177}                           # flee, called away: never in a fight the story waits for
STORY_CALLS=(189,381,383,384,502)            # moves with which story bosses summon helpers
ATTACK,CALL_SAME=75,178
FAMILIES=[(1,2,3),(4,5,6),(7,8,9),(10,11,12),(13,14,15),(16,17),(54,57,61),(55,58,61),(115,116,117),(111,112,113,100),(97,98)]
FLEXIBLE=set(range(144,150))|{153,154,155,156,157,158,176,177,178,179,180,379,262,389,390,391,150,151}|set(range(159,176))|set(range(367,379))|set(range(218,224))|{387,388,493}
# ---------------------------------------------------------------- who fights with what
CLASSES=0x39b0c0; GRIPS=0x39e070        # in the program: five skill classes per hero; per hero (weapon type, set of movements) pairs, ended by 255
ARMS={1:(1,6),2:(2,),3:(3,),7:(4,),8:(14,5),9:(12,),11:(10,),12:(11,),13:(7,),15:(8,9)}      # skill class: weapon types
OWN_GRIP=({1:1,2:3,3:2},{4:1,14:2,12:3,5:5},{11:1,7:2,10:3,1:5},{6:1,1:1,7:2,9:6,8:5})      # the sets every hero has
GRIP=({4:1,14:1,5:1,12:3,6:1,10:1,11:2,7:3,9:2,8:2},{1:2,6:2,2:3,3:5,10:2,11:5,7:3,9:5,8:5},{6:5,2:2,3:1,4:2,14:3,5:1,12:2,9:3,8:3},{2:2,3:1,4:1,14:1,5:1,12:2,10:1,11:1})      # and the nearest one for a foreign weapon
def deal_party(dat,skill,param0,rng):
    """Deals the twelve weapon trees out among the heroes. Whoever gets a tree can hold those weapons, moves with them, and nobody else can. Armour is dealt piece by piece.
    A tree is a class number in three places: the program's list per hero, the skill table and the weapon itself."""
    dat=bytearray(dat); n,=struct.unpack_from('<I',skill); rec=[(0x10+8*k,)+struct.unpack_from('<HBBH',skill,0x10+8*k) for k in range(n)]
    own=[[t for t in TREES if TREES[t][0]==c] for c in range(4)]; trees=[t for o in own for t in o[:3]]
    moves=lambda ts:{r[4] for r in rec if r[1] in ts and r[4]<2000}; listed={a for c in range(4) for a in struct.unpack_from('<24H',param0,0xba0+0x90*c)}
    while True:
        z=trees[:]; rng.shuffle(z); deal=[z[3*c:3*c+3] for c in range(4)]
        room=lambda c,part,d:len({a for a in struct.unpack_from('<72H',param0,0xb60+0x90*c)[part] if a and a!=65535}-(moves(own[c][:3])-moves(own[c][3:]))|{a for a in moves(d) if a in listed})      # the menu has room for 24
        twice=lambda d:any(moves([x])&moves([y]) for x in d for y in d if x<y)      # the game would look a shared move up in one of the two trees only
        if all(len({t&255 for t in d})==3 and not twice(d) for d in deal) and all(any(t>>8!=c for t in d) for c,d in enumerate(deal)) and all(room(c,slice(32,56),d)<=24 for c,d in enumerate(deal)): break
    can={}
    for c,d in enumerate(deal):
        for t in d: can[t&255]=can.get(t&255,0)|1<<c
    wear=[]
    for k in range(struct.unpack_from('<I',dat)[0]):
        o=0x40+48*k; i,cat=struct.unpack_from('<HB',dat,o)
        if cat==1: dat[o+12]=can[next(q for q,v in ARMS.items() if dat[o+3] in v)]
        elif cat in(2,3,4) and dat[o+12]!=15: new=rng.randrange(1,15); wear.append((i,dat[o+12],new)); dat[o+12]=new
    return bytes(dat),deal,can,wear
def teach_party(deal,skill,param,magic,param0):
    """The other half of it: the skill table, the menus and the program. Returns (skills, param, {address: bytes}, addresses of branches that are always taken)."""
    skill,param=bytearray(skill),bytearray(param); n,=struct.unpack_from('<I',skill); rec=[(0x10+8*k,)+struct.unpack_from('<HBBH',skill,0x10+8*k) for k in range(n)]
    own=[[t for t in TREES if TREES[t][0]==c] for c in range(4)]; moves=lambda ts:{r[4] for r in rec if r[1] in ts and r[4]<2000}
    tag={t:c<<8|t&255 for c,d in enumerate(deal) for t in d}; swords=1 in {t&255 for t in deal[2]}; code=[]
    for o,t,_,p,a in rec:
        if t in tag: struct.pack_into('<H',skill,o,tag[t])
        if a==2013 and (tag.get(t,t)!=t or swords): struct.pack_into('<H2s',skill,o+4,2043,b'\x04\x14')     # 'can now equip swords' is written for Jessica's knives alone
    if swords:                                            # and her swords count as knives
        for a in (0x203d14,0x2638e0,0x355918): code.append(a)
    five=b''.join(bytes([t&255 for t in deal[c]]+[t&255 for t in own[c][3:]]) for c in range(4)); grips=b''
    for c,d in enumerate(deal):
        look=OWN_GRIP[c]|{k:v for k,v in GRIP[c].items() if k not in OWN_GRIP[c]}; pairs=[(0,4)]+[(w,look[w]) for t in d for w in ARMS[t&255]]; assert len(pairs)<8
        grips+=bytes(x for p in pairs for x in p).ljust(16,b'\xff')
    for c in range(4):                                    # the menus list every move a hero can have: spells, abilities, and what works outside a fight
        o=0xb60+0x90*c; bat,abil,field=(list(struct.unpack_from(f'<{m}H',param,o+a)) for m,a in ((32,0),(24,64),(16,112)))
        keep=moves(own[c][3:])|{269,694}
        if c in CASTERS: keep|={struct.unpack_from('<H',magic,0x20+256*CASTERS.index(c)+8*k)[0] for k in range(32)}
        lost=moves(own[c][:3])-keep; get=[r[4] for t in deal[c] for r in rec if r[1]==t and r[4]<2000 and r[4] not in keep]; everyone=[struct.unpack_from('<72H',param0,0xb60+0x90*q) for q in range(4)]
        for lst,part,size in ((bat,slice(0,32),32),(abil,slice(32,56),24),(field,slice(56,72),9)):
            known={a for v in everyone for a in v[part]}-{0,65535}; new=[a for a in lst if a not in (0,65535) and a not in lost]; new+=[a for a in dict.fromkeys(get) if a in known and a not in new]
            if size==9: new=new[:9]                       # a tenth (Kazing for the Hero) still works in battle
            assert len(new)<=size,(c,size,new); lst[:]=new+[0]*(size-len(new))+([65535]*7 if size==9 else [])
        struct.pack_into('<72H',param,o,*bat,*abil,*field)
    return bytes(skill),bytes(param),{CLASSES:five,GRIPS:grips},code
MENUS=(('meswin/system_l_1.mes',0),('meswin/system_s_1.mes',0),('title/title_1.mes',0),('menu/cmd4_1.pac',0x1dfc0))      # where the encoded menu texts are; the number is where they start in the file
def menu_code(s): return b''.join(struct.pack('<H',0xff02 if c==' ' else ord(c)-(0x25 if c.islower() else 0x22)) for c in s)
def label_party(disc,deal):
    """The menus name the skills by hero and place, not by class: the level-up screen would go on showing everybody's old weapons. Returns patches [(position, bytes)].
    A text file: u16 number of texts, u16 0, per text (u16 number, u16 length of the text before it in letters), then the texts, two bytes a letter."""
    own=[[t for t in TREES if TREES[t][0]==c] for c in range(4)]; out=[]
    for f,at in MENUS:
        o,z=disc.idx[f]; b=disc.read(o,z)[at:]; n,=struct.unpack_from('<H',b); E=[struct.unpack_from('<2H',b,4+4*k) for k in range(n)]; pos=[4+4*n]
        for _,l in E[1:]: pos.append(pos[-1]+2*l)
        top=pos[-1]; pos.append(top); text={i:b[pos[k]:pos[k+1]] for k,(i,_) in enumerate(E[:-1])}; new=dict(text)
        for c in range(4):
            for s,t in enumerate(deal[c]):
                a,q=300+10*c+s,TREES[t][0]; old=own[q].index(t)
                if f.startswith('meswin'): new[a]=text[300+10*q+old]
                if 1160+5*c+s in text: new[1160+5*c+s]=text[1160+5*q+old]                    # what the skill is good for
            for first in (180,1120,5410,40100):                                               # lists of all five
                x=text.get(first+c)
                if x is None: continue
                done=b''
                for s in range(3):
                    w=menu_code(TREES[own[c][s]][1]); i=next(i for i in range(0,len(x),2) if x.startswith(w,i)); done+=x[:i]+menu_code(TREES[deal[c][s]][1]); x=x[i+len(w):]
                new[first+c]=done+x
        table=b''.join(struct.pack('<2H',i,l if not k else len(new[E[k-1][0]])//2) for k,(i,l) in enumerate(E)); body=b''.join(new[i] for i,_ in E[:-1])
        assert len(body)==top-pos[0],f; out.append((o+at+4,table+body))
    return out
SAYS='bin_ext/actextmsg_text_2_1.txt'; CALLED=('<Cap><hero>','Yangus','Jessica','Angelo')
def say_skills(disc,skill,words,deal=None):
    """What a fight's end says about skills is written out per hero, place and step (38000+500*hero+100*place+10*step, and one more for what is learned). Written again to fit the table."""
    o,z=disc.idx[SAYS]; b=disc.read(o,z).rstrip(b'\0'); own=[[t for t in TREES if TREES[t][0]==c] for c in range(4)]; line=re.compile(rb'(ACT_EXT_MES_TEXT\s+(\d+),")((?:[^"\\]|\\.)*)"'); old={int(m[2]):m[3].decode('cp932') for m in line.finditer(b)}
    at=lambda c,s,step:38000+500*c+100*s+10*step
    def move(text,a,c):                                   # the words of hero a, said of hero c
        if a==c: return text
        text=text.replace(CALLED[a],CALLED[c]).replace('<hero>',CALLED[c])
        for he,she in (('he','she'),('He','She'),('his','her'),('His','Her')): text=re.sub(rf'\b{he if c==2 else she}\b',she if c==2 else he,text) if (a==2)!=(c==2) else text
        return text
    rows=lambda t:[struct.unpack_from('<HBBH',t,0x10+8*k) for k in range(struct.unpack_from('<I',t)[0])]
    was=rows(disc.table('skilllist6.bin')); says={}       # reward: [(tree, who, text)]
    for t,step,p,a in was:
        c=TREES[t][0]; x=old.get(at(c,own[c].index(t),step)+1)
        if p<=100 and x: says.setdefault(a,[]).append((t,c,x))
    new={}; five=[list(deal[c])+own[c][3:] if deal else own[c] for c in range(4)]
    for (t,step,p,a0),(_,_,_,a) in zip(was,rows(skill)):
        c=next(q for q in range(4) if t in five[q]); s=five[c].index(t); q=TREES[t][0]; i=at(c,s,step); j=at(q,own[q].index(t),step)
        if j in old: new[i]=move(old[j],q,c)
        if p>100: continue
        if i+1 not in old: continue                       # the last step of the swords: the program picks 38098 or 38099 instead
        if a in says and not (a!=a0 and 'improves' in says[a][0][2]): _,q,x=min(says[a],key=lambda v:(v[0]!=t,v[1]!=c)); new[i+1]=move(x,q,c)
        else: new[i+1]=f'{CALLED[c]} learns {words.get(a) or "a new skill"}!'
    if deal:                                              # two moves are taught by the program itself, to whoever holds a sword
        for i,w in ((38098,'Gigaslash'),(38099,'Gigagash'),(38498,'Gigaslash')): new[i]=w+' is learned!'
    b=line.sub(lambda m:m[1]+new[int(m[2])].encode('cp932')+b'"' if int(m[2]) in new else m[0],b); over=len(b)-z+1
    if over>0: b=b.replace(b'";\n',b'";',over)           # line breaks between the texts are only for people
    assert len(b)<z,(len(b),z); return [(o,b.ljust(z,b'\0'))]
def arm_models(disc,dat):
    """The model of a thing in somebody's hand is called 'item/c%d...', with the holder's number, and only its usual holders have one. Where a new holder has none, everybody borrows an existing one."""
    o,z=disc.idx['bin_ext/itemstr1_1.lst']; t=disc.read(o,z); mask={struct.unpack_from('<H',dat,0x40+48*k)[0]:dat[0x4c+48*k] for k in range(struct.unpack_from('<I',dat)[0])}; swap={}
    have=lambda n,name:f'item/c{n}{name}.chr' in disc.idx or f'item/c{n}{name}b.chr' in disc.idx
    lines=[]
    for l in t.split(b'\n'):                               # the digit is one letter shorter than %d: a space at the end of the line makes up for it
        m=re.match(rb'MDL\s+(\d+)',l)
        if m:
            i=int(m[1]); n0=len(l); end=l[-1:] if l.endswith(b'\r') else b''; b=l[:-1] if end else l
            def one(q):
                name=q[1].decode(); who=[(1,2,4,3)[c] for c in range(4) if mask.get(i,0)>>c&1]; got=[n for n in (1,2,3,4) if have(n,name)]
                if not got or all(n in got for n in who): return q[0]
                n=next((n for n in who if n in got),got[0]); swap[name]=n; return b'"c%d%s"'%(n,q[1])
            b=re.sub(rb'"c%d([a-z]+\d+)"',one,b); l=b.ljust(n0-len(end))+end
        lines.append(l)
    new=b'\n'.join(lines); assert len(new)==len(t); return [(o,new)] if new!=t else [],swap
def roll_growth(param,rng):
    """What a hero gains with every level - HP, MP, strength and so on - is dealt out anew: each kind of gain keeps its 99 steps but goes to another hero.
    Jessica and Angelo join late and gain no skill points before level 10 and 13. So skill points keep the start of the hero who gets them, and only the pace after that is somebody else's."""
    new=bytearray(param); log=[]
    for k,n in enumerate(('HP','MP','strength','agility','resilience','wisdom','skill points')):
        to=list(range(4)); rng.shuffle(to)
        for c,f in enumerate(to): new[0x20+704*c+99*k:0x20+704*c+99*k+99]=param[0x20+704*f+99*k:0x20+704*f+99*k+99]
        if n=='skill points':
            row=lambda c:param[0x20+704*c+99*k:0x20+704*c+99*k+99]; first=lambda v:next(i for i,x in enumerate(v) if x)
            for c,f in enumerate(to):
                v=row(f); a,b=first(v),first(row(c)); add=lambda t:sum(v[:a+int(t)])+(t-int(t))*(v[a+int(t)] if a+int(t)<99 else 0); at=[round(add(i*(99-a)/(99-b))) for i in range(100-b)]
                new[0x20+704*c+99*k:0x20+704*c+99*k+99]=bytes(b)+bytes(y-x for x,y in zip(at,at[1:]))
        log.append((n,to))
    return bytes(new),log
class Swaps(dict): model={}                 # old monster -> new one; model: whose numbers a place uses instead of its own
def monster_data(disc):
    p=disc.table('btl_monster_param_10.bin'); t=disc.table('tiledata_10.bin'); at={}; u=lambda b,o:struct.unpack_from('<H',b,o)[0]
    for k in range(603):
        i=u(p,80+128*k+122)
        if i: at.setdefault(i,80+128*k)
    slots=[80+64*k+18+4*j for k in range(395) for j in range(10)]; sets=[0x6310+16*k+4*j for k in range(129) for j in range(4)]
    wild={u(t,o) for o in slots}&set(at)
    scripted={u(t,o) for o in sets if (o-0x6310)//16>30}
    return p,t,at,slots,sets,wild,scripted
def sizes(disc):
    """encounter id -> (width, model memory in KB, extra KB per copy)"""
    b=disc.table('btl_monster_id_6.bin') if disc.where('btl_monster_id_6.bin') else disc.read(*disc.idx['bin/btl_monster_id_6.bin']); w={}; m={}
    for k in range(603):
        r=b[0x40+128*k:0xc0+128*k]
        if len(r)==128: w.setdefault(struct.unpack_from('<h',r,0x68)[0],struct.unpack_from('<i',r,0x60)[0])
    for l in disc.read(*disc.idx['bin/mons_mem.txt']).split(b'\n'):
        c=l.split(b'\t')
        if len(c)>3 and c[0].isdigit() and int(c[0]): m.setdefault(int(c[0]),(int(c[1]),int(c[2])))
    return {i:(w[i],)+m[i] for i in w if i in m}
def fit_move(a,L,first):
    if L<9 and (178<=a<=190 or a in (379,381,382,385,386,538)): return ATTACK      # a party of two that kills one a round would never be done; the original starts at 11
    if a in FLEXIBLE or a==ATTACK or a==0: return a
    if 181<=a<=190 or a in (382,385,386,538): return CALL_SAME
    for f in FAMILIES:
        if a in f:
            ok=[x for x in f if x in first and first[x]<=L+2]
            return max(ok,key=lambda x:first[x]) if ok else ATTACK
    return a if first[a]<=L*1.25+3 else ATTACK
def roll_monsters(disc,p,rng,helpers=False,mode='random',strength='area',metals=True,mimics=True):
    """Species trade places one for one. The newcomer takes the old one's level, stats, exp, gold; it keeps its look and its moves,
    with spells moved up or down a tier and moves that are too strong for the area turned into a plain attack."""
    _,t,at,slots,sets,wild,scripted=monster_data(disc); H=lambda b,o:struct.unpack_from('<H',b,o)[0]; act=disc.table('btl_action_def_18.bin')
    wild=wild|{HOUNDS}; pin=AREA_MONSTERS|({124,204,319,378} if helpers else set())|(set() if metals else METALS)|(set() if mimics else {122,210,211});  # helpers of story bosses stay put if bosses do
    size=sizes(disc); lvl=lambda i:p[at[i]+38]; moves=lambda i:struct.unpack_from('<6H',p,at[i]+98)
    first={}                                              # lowest area level at which the original game uses each move
    for i in wild:
        for a in moves(i): first[a]=min(first.get(a,99),lvl(i))
    first[9]=26                                           # Kaboom: one freak user at level 8 would allow it everywhere
    sea=lambda i:p[at[i]+34]==6; to={}
    for grp in (sorted(i for i in wild-pin if sea(i)),sorted(i for i in wild-pin if not sea(i))):
        while True:
            new=grp[:]; rng.shuffle(new)
            if mode=='similar': z=neighbours(grp,lvl,rng,max(3,len(grp)//10)); new=[z[a] for a in grp]
            for k,(a,b) in enumerate(zip(grp,new)):       # nobody stays home
                if a==b:
                    j=(k+1)%len(new)
                    if mode=='similar': j=min((j for j in range(len(grp)) if j!=k and new[j]!=a and grp[j]!=b),key=lambda j:abs(lvl(grp[j])-lvl(a)))
                    new[k],new[j]=new[j],new[k]
            z=dict(zip(grp,new)); h=z.get(HOUNDS)         # eight of these must fit on screen and in memory
            if h and (h in METALS or size[h][0]>18 or size[h][1]+8*size[h][2]>1700): continue
            if all(a!=b for a,b in zip(grp,new)): break
        to.update(zip(grp,new))
    if strength=='original':                              # nothing is scaled, but half of what lives around the first town is something a beginner can beat
        ok=lambda x:not sea(x) and not {x,to[x]}&(METALS|{HOUNDS}); early=[x for x in sorted(to) if ok(x) and lvl(x)<=4]; rng.shuffle(early)
        for x in early[:(len(early)+1)//2]:
            if lvl(to[x])>8:
                y=[y for y in sorted(to) if ok(y) and y not in early and lvl(to[y])<=8 and to[y]!=x and to[x]!=y]
                if y: y=rng.choice(y); to[x],to[y]=to[y],to[x]
    fit=lambda a,L:fit_move(a,L,first)
    near={}                                               # a metal's place is filled at the strength of an ordinary monster met there
    tiles=lambda i:{(o-80)//64 for o in slots if H(t,o)==i}
    for m in sorted(METALS-pin):
        tm=tiles(m); mates=sorted((lvl(i),i) for i in sorted(wild-pin-METALS-{HOUNDS}) for _ in tm&tiles(i)); L=mates[len(mates)//4][0]    # metals come in big groups and turn up early: a modest neighbour
        near[m]=(v:=sorted((struct.unpack_from('<I',p,at[i]+44)[0],i) for i in {i for l,i in mates if abs(l-L)<=2}))[len(v)//2][1]
    fights={to[H(t,o)] for o in sets if (o-0x6310)//16>30 and H(t,o) in to}
    if strength!='area':                                  # not in story fights, which must stay winnable
        dice=random.Random(rng.random()); plain=sorted(wild-pin-METALS-{HOUNDS})
        for x,y in to.items():
            if y in fights or x in METALS or y in METALS or HOUNDS in (x,y): continue
            if strength=='original': near[x]=y; continue
            L=lvl(x); want=L*2**dice.uniform(-1,1); want=min(want,L*1.3+1) if L<=8 else want; same=[i for i in plain if sea(i)==sea(x)]   # gentle where the journey starts
            near[x]=min(same,key=lambda i:(abs(lvl(i)-want),dice.random()))
    q=bytearray(p); log=[]
    for x,y in to.items():                                # y now lives where x lived
        a,b=at[near.get(x,x)],at[y]; L=p[a+38]; q[b+38]=L; q[b+44:b+72]=p[a+44:a+72]
        q[b+76:b+78]=p[a+76:a+78]; q[b+116]=p[a+116]; q[b+118]=p[a+118]
        mv=[fit(m,L) for m in moves(y)]
        if y in fights: mv=[ATTACK if m in RUNAWAY else m for m in mv]
        struct.pack_into('<6H',q,b+98,*mv)
        if y in METALS:                                   # still a metal: tiny HP, huge defence, runs, and exp far above the local rate
            old,new=struct.unpack_from('<7I',p,b+44),struct.unpack_from('<7I',p,a+44); rate=old[5]/struct.unpack_from('<I',p,at[near[y]]+64)[0]
            struct.pack_into('<7I',q,b+44,old[0],old[1],old[2],min(old[3],new[3]),old[4],min(60000,max(1,round(new[5]*rate))),old[6])
        mp=max([act[0x70+80*m] for m in mv if m]+[0]); M=lambda b_,o:struct.unpack_from('<I',b_,o+48)[0]
        struct.pack_into('<I',q,b+48,max(M(p,a),M(p,b),mp*3))
        log.append((L,x,y,sum(m!=n for m,n in zip(mv,moves(y)))))
    tile=bytearray(t)
    for o in slots+sets:
        v=H(t,o)
        if v in to: struct.pack_into('<H',tile,o,to[v])
    hab=bytearray(disc.table('habitat_2.bin'))            # bestiary: where each species lives
    assert struct.unpack_from('<2I',hab,0x20)==(708,0x40)
    for k in range(708):
        o=0x42+4*k; v=H(hab,o)
        if v in to: struct.pack_into('<H',hab,o,to[v])
    to=Swaps(to); to.model=near; return bytes(q),bytes(tile),bytes(hab),to,sorted(log)
NO_TRICK=re.compile('ATTACK|MESSAGE|MASSAGE|GUARD|DO NOTHING|PARAMETER|CALL|Called|Flee|Definite|Slime Comb|Kamikazee|MASSIVE HIT 2|PSYCHE UP [234]')
IDLE={'歩き','走り','ガード','ガード入り','ガード戻り','マヒ','立ち','立ち2','ダメージ','眠りマヒ','避け','逃げ','死に'}      # walking, guarding, being hit: no move needs these
def motions(disc):
    """monster id -> names of the motions its model has"""
    b=disc.table('btl_monster_id_6.bin') if disc.where('btl_monster_id_6.bin') else disc.read(*disc.idx['bin/btl_monster_id_6.bin']); own={}; files={}
    for k in range(603):
        r=b[0x40+128*k:0xc0+128*k]; f='chara/'+r[0x20:0x5c].split(b'\0')[0].decode('latin1')
        if len(r)<128 or f not in disc.idx: continue
        if f not in files: files[f]={x.decode('cp932','replace') for x in re.findall(rb'KEY\s+"([^"]+)"',disc.read(*disc.idx[f]))}-IDLE
        own.setdefault(struct.unpack_from('<h',r,0x68)[0],files[f])
    return own
def roll_tricks(disc,mon,tile,rng):
    """Roaming monsters learn each other's spells, breaths, dances and special moves. A monster only learns what its model can act out:
    it has every motion that all original users of the move share. Nothing stronger than the area can take; plain attacks, calls for help and story fights stay."""
    p,t,at,slots,sets,wild,_=monster_data(disc); H=lambda b,o:struct.unpack_from('<H',b,o)[0]; act=disc.table('btl_action_def_18.bin'); word=action_names(disc); own=motions(disc)
    moves=lambda b,i:struct.unpack_from('<6H',b,at[i]+98); story={H(tile,o) for o in sets if (o-0x6310)//16>30}|{124,204,319,378}
    trick=lambda m:m and m!=ATTACK and not NO_TRICK.search(word.get(m,'ATTACK')); first={}; need={}
    for i in wild&set(own):
        for m in moves(p,i):
            if trick(m): first[m]=min(first.get(m,99),p[at[i]+38]); need[m]=need.get(m,own[i])&own[i]
    first[21]=max(16,first.get(21,0))                     # Thwack, like Whack
    if 9 in first: first[9]=26                            # Kaboom: see roll_monsters
    q=bytearray(mon); log=[]
    for i in sorted((wild|{HOUNDS})&set(own)-AREA_MONSTERS-METALS-story):
        L=q[at[i]+38]; old=moves(mon,i); can=sorted(m for m in need if need[m]<=own[i] and first[m]<=(L if m in (19,21,23,90) else L*1.25+3) and m not in old)     # instant death: never early
        spots=[k for k in range(6) if trick(old[k])]; plain=[k for k in range(6) if old[k]==ATTACK]
        if len(plain)>2 and len(spots)<3: spots.append(rng.choice(plain))                       # everybody gets something new, and still hits things
        new=list(old)
        for k in spots:
            if not can: break
            z=[m for m in can if first[m]>=L*.4] or can; m=rng.choice(z if rng.random()<.75 else can); can.remove(m); new[k]=m
        if new==list(old): continue
        mp=max(act[0x70+80*m] for m in new if m); struct.pack_into('<6H',q,at[i]+98,*new); struct.pack_into('<I',q,at[i]+48,max(struct.unpack_from('<I',q,at[i]+48)[0],mp*3))
        log.append((L,i,[(a,b) for a,b in zip(old,new) if a!=b]))
    return bytes(q),sorted(log)
def roll_arena(disc,mon,tile,rng):
    """The rival teams of the monster arena (preset groups 76-99, two ranks lower to higher) get new members. Each rival has a record of its own, used nowhere else.
    The numbers belong to the place, so every rank stays as hard as it was; moves too strong for a rank step down or become a plain attack."""
    H=lambda b,o:struct.unpack_from('<H',b,o)[0]; at=monster_data(disc)[2]; size=sizes(disc); teams=[[0x6310+16*g+4*j for j in range(3)] for g in range(76,100)]; moves=lambda b,i:struct.unpack_from('<6H',b,at[i]+98)
    rank={}; first={}
    for n,v in enumerate(teams):
        for o in v: rank.setdefault(H(tile,o),n)
    for i,n in rank.items():
        for m in moves(mon,i): first[m]=min(first.get(m,99),n)
    ids=sorted(set(rank)-{870}); fits=lambda v:sum(size[i][0] for i in v)<=129 and sum(size[i][1]+size[i][2]*v.count(i) for i in set(v))<=1816     # 870: the liquid metal slime stays; limits: the original's largest team
    while True:
        new=ids[:]; rng.shuffle(new); to=dict(zip(ids,new)); to[870]=870
        if all(fits([to[H(tile,o)] for o in v]) for v in teams): break
    q=bytearray(mon); out=bytearray(tile)
    for x,y in to.items():
        a,b=at[x],at[y]; q[b+38]=mon[a+38]; q[b+44:b+48]=mon[a+44:a+48]; q[b+52:b+64]=mon[a+52:a+64]; q[b+116]=mon[a+116]; q[b+118]=mon[a+118]; mv=[]
        for m in moves(mon,y):
            f=next((f for f in FAMILIES if m in f),(m,)); ok=[z for z in f if first.get(z,99)<=rank[x]+4]; mv.append(m if m in ok or not m else max(ok,key=lambda z:first[z]) if ok else ATTACK)
        struct.pack_into('<6H',q,b+98,*mv)
        struct.pack_into('<I',q,b+48,max(struct.unpack_from('<I',mon,k+48)[0] for k in (a,b)))
    for v in teams:
        for o in v: struct.pack_into('<H',out,o,to[H(tile,o)])
    return bytes(q),bytes(out),[([H(tile,o) for o in v],[H(out,o) for o in v]) for v in teams]
def roll_rewards(p,rng):
    """Experience and gold of every monster, times anything from a quarter to four."""
    q=bytearray(p); log=[]
    for o in range(80,80+128*603,128):
        v=struct.unpack_from('<2I',p,o+64); w=[min(65000,max(1,round(x*4**rng.uniform(-1,1)))) if x else 0 for x in v]
        if any(v): struct.pack_into('<2I',q,o+64,*w); log.append((struct.unpack_from('<H',p,o+122)[0],v,w))
    return bytes(q),log
def roll_drops(disc,items,p,rng,mode='shuffle',worth=None):
    """Every item dropped by a roaming monster changes hands; drop rates stay. Story fights and quest items are left alone."""
    _,t,at,_,_,wild,_=monster_data(disc); slots=[]
    for i in sorted(wild):
        for o in (at[i]+72,at[i]+74):
            v=struct.unpack_from('<H',p,o)[0]
            if v and items[v]['cat']!=7 and v not in FIXED: slots.append((i,o,v))
    pool=[v for *_,v in slots]; rng.shuffle(pool); q=bytearray(p)
    if mode=='similar': z=neighbours(list(range(len(slots))),lambda k:worth(slots[k][2]),rng,max(3,len(slots)//14)); pool=[slots[z[k]][2] for k in range(len(slots))]
    if mode=='chaos':
        every=[i for i,x in sorted(items.items()) if 1<=x['cat']<=6 and i not in NOT_SOLD|FIXED|{IRON_NAIL}]
        pool=[v if v==IRON_NAIL else rng.choice(every) for v in pool]
    for (i,o,v),n in zip(slots,pool): struct.pack_into('<H',q,o,n)
    return bytes(q),[(i,v,n) for (i,o,v),n in zip(slots,pool)]

# ---- strength that answers to the gear rolled. Every monster is compared with the one it replaced: how long the party needs to beat it, and how much of the
# party's HP one of its turns costs, counting its real moves (spells and breaths do fixed damage, whatever its attack). HP, attack and moves are then
# adjusted so the newcomer is about the threat its place had in the original game, against a party wearing what this seed's shops and chests offer.
# Checked by playing out battles in bulk: tools/simfight.py.
ARRIVE={0:1,1:1,2:1,3:6,4:9,5:9,6:11,8:11,9:13,10:13,11:14,12:17,13:17,14:19,15:19,16:20,17:21,18:21,20:23,24:27,25:27,26:27,28:29,29:31,30:31,34:36,35:36,37:36,38:36,39:38,40:38,41:38,42:42,43:42,44:17,45:34,46:33,47:33,49:33,51:33}   # shop -> area level around it (estimated from stock and prices)
JOIN=(1,1,11,13)
AREA={'m01':1,'d01':4,'s50':3,'m02':6,'t01':8,'m03':9,'s01':11,'x02':12,'s02':13,'d05':13,'m06':14,'c02':15,'s08':15,'d02':16,'s11':10,'d09':18,'m04':19,'s05':20,'d03':21,'s13':22,'c03':24,'d04':25,'m05':26,'m10':26,'r02':26,'x04':27,'s16':38,'s25':27,'x03':29,'c04':30,'m08':31,'t03':33,'m09':34,'d10':35,'s14':35,'d07':37,'m07':37,'x01':38,'m12':39,'t02':40,'t04':40,'c01':24,'x05':43,'s18':8,'s22':30,'s35':42,'s36':42,'s40':42,'s41':30,'s42':42,'d06':44,'d11':50,'d12':50,'m11':50,'r01':44}   # map -> area level when the story gets there (estimated)
DIFFICULTY={0:'Off',3:'Relaxed',5:'Normal',7:'Tough',10:'Brutal'}
THREAT=((0,.5),(3,.88),(5,1.25),(7,1.7),(10,2.6))        # setting -> threat aimed for. Because no single hit may be extreme, 1.25 plays out about like the original game
def threat_of(n): a,b=next((a,b) for a,b in zip(THREAT,THREAT[1:]) if n<=b[0]); return a[1]*(b[1]/a[1])**((n-a[0])/(b[0]-a[0]))
LUCK=.15                                                 # how much of a lucky (or unlucky) start in gear stays with the player
def grown(param,c,stat,L): return sum(param[0x20+704*c+99*stat:][:L])      # stats: HP MP strength agility resilience wisdom skill points
def party_level(L): return max(1,round(L if L<=9 else 9+(L-9)*.85))        # usual party level where monsters are level L
def hit(a,d): return max(a/2-d/4,a/16,.5)
FACTOR={129:1.5,139:1.5,264:.8,286:.5,364:.5,376:.5,404:1.1,405:1.3,423:.5,424:.7,492:1.3,493:1.25,**{k:1.25 for k in range(159,175)}}    # special attacks, compared with a plain one
PSYCHE={262:1,389:1,494:2,390:4,391:4}; TENSION=(1,1.7,3,5,7.5)                # moves that raise tension, and what the next attack is multiplied by
BY_LEVEL={109:(3,10),110:(2,30),406:(2,30),407:(3,0),417:(2,10),418:(2,20),419:(2.5,0),420:(3,0)}                                    # damage = a x level + b
class Journey:
    """What the party is worth along the way, with a given set of gear, shops and chests."""
    def __init__(s,disc,items):
        s.items=items; s.act=disc.table('btl_action_def_18.bin'); s.grow=disc.table('p_paramlist6.bin'); s.seen={}; s.magic=disc.table('magiclist3.bin')
    def learned(s,m):
        out={}
        for c in range(3):
            for k in range(32):
                mv,L=struct.unpack_from('<2H',m,0x20+256*c+8*k)
                if mv: out.setdefault(CASTERS[c],[]).append((L,mv))
        return out
    def world(s,start,shoplog,cfg,magic=None,moved={}):
        """Gear on offer: (level, item, chance to have it), best first. shoplog: (shop, item, price of its shelf)."""
        out=[(max(ARRIVE[k],(c/60)**(2/3)),i,.9) for k,i,c in shoplog if k in ARRIVE and 1<=s.items[i]['cat']<=4]; f=0
        for m in ROW.finditer(cfg):
            n=m[2].decode(); n=moved.get(n[:6],n[:6])+n[6:]; t,v=int(m[3]),int(m[4]); f+=n.startswith('f01')
            if t==0 and v in s.items and 1<=s.items[v]['cat']<=4: out.append((max(AREA.get(n[:3],3+f*.42),{1:17,2:32}.get(int(m[5].split(b',')[-1]),0))+1,v,.8 if '-tbox-' in n else .45))
        return start,sorted(out,key=lambda x:-s.items[x[1]]['power']),s.learned(magic or s.magic)
    def team(s,world,L,boss=False):
        """[(attack, defence, HP, times a plain hit, damage of the best spell)] of everyone in the party by then"""
        L=max(1,round(L)); key=(id(world),L,boss)
        if key in s.seen: return s.seen[key]
        start,gear,spells=world; out=[]; l=party_level(L)+(2 if boss and L>9 else 0)
        for c,(_,bit) in enumerate(WHO):
            if JOIN[c]>L: continue
            best=[]
            for _,w,cat in SLOTS:
                e=0; left=1; i,=struct.unpack_from('<H',start,GEAR+16*c+2*w); floor=s.items[i]['power'] if i else 0
                for a,i,p in gear:                       # expected value of the best piece found or bought so far
                    x=s.items[i]
                    if a<=L and x['cat']==cat and x['who']&bit:
                        if x['power']<=floor or left<.02: break
                        e+=left*p*x['power']; left*=1-p
                best.append(e+left*floor)
            g=lambda k:grown(s.grow,c,k,l); magic=0
            for sl,mv in spells.get(c,()):
                r=s.act[0x70+80*mv:0xc0+80*mv]
                if sl<=l and r[15]==1 and 0<r[14]<18: lo,hi,_,w0,w1=struct.unpack_from('<5H',s.act,56112+18*r[14]); magic=max(magic,(lo+(hi-lo)*max(0,min(1,(g(5)-w0)/(w1-w0))))*(.85 if r[2]==1 else 1.3)*min(1,g(1)/max(1,r[0])/6))      # a fight lasts six rounds or more: MP for fewer casts counts for less
            buff=1.2 if boss and l>=14 else 1
            out.append((g(2)+best[0],(g(4)+sum(best[1:]))*buff,g(0),(1 if l<11 else 1.2 if l<18 else 1.5 if l<26 else 1.9)*(1.3 if buff>1 else 1),magic))
        s.seen[key]=out; return out
    def pace(s,team,defence): return sum(max(hit(a,defence)*k,m) for a,_,_,k,m in team)      # damage the party does per round
    def wounds(s,m,atk,level,hp,team):
        """(damage from one use of move m that grows with attack, damage that does not), as a share of the whole party's HP"""
        if not m or 0x70+80*m+80>55952: return 0,0
        r=s.act[0x70+80*m:0xc0+80*m]; every=r[2]>1; tot=sum(x[2] for x in team); share=1 if every else 1/len(team); each=lambda f:sum(min(x[2],f(x)) for x in team)*share/tot
        if m in (153,154): return each(lambda x:atk),0
        if m in (229,399): return each(lambda x:hit(atk,x[1])*.5+(150 if m==229 else 67)),0
        if m in BY_LEVEL: return 0,each(lambda x:BY_LEVEL[m][0]*level+BY_LEVEL[m][1])
        if m==125: return 0,each(lambda x:x[2]*.7)
        if m==175: return 0,each(lambda x:hp*.25)
        if m in FACTOR or r[15]==1 and r[14]==0: return each(lambda x:hit(atk,x[1])*FACTOR.get(m,1)),0
        if r[15]==1: lo,hi=struct.unpack_from('<2H',s.act,56112+18*r[14]+10); return 0,each(lambda x:(lo+hi)/2)
        if r[15]==3: return 0,each(lambda x:x[2]*.12)
        if r[15] in (9,10,20,21,28): return 0,.05*(1 if every else .4)      # a lost turn costs about this much
        return 0,0
    def tension(s,mv):
        """What psyching up multiplies this monster's attacks by, on average"""
        up=[PSYCHE[m] for m in mv if m in PSYCHE]; n=len(up)/6
        if not up: return 1
        if n==1: return 0
        return sum(n**k*(1-n)*TENSION[min(4,round(k*sum(up)/len(up)))] for k in range(30))
    def harm(s,mv,atk,level,hp,team): t=s.tension(mv)/6; return [sum(v)*t for v in zip(*(s.wounds(m,atk,level,hp,team) for m in mv))]
    def blow(s,atk,team,mv=()): k=.75 if {153,154}&set(mv) else 0; return sum(max(hit(atk,x[1]),atk*k)/x[2] for x in team)/len(team)      # its hardest hit, as a share of the HP of whoever takes it
    def mending(s,mv,team,defence):
        """Share of the party's damage that this monster heals away each round"""
        return sum({20:800,21:220,22:1200}.get(r[14],sum(struct.unpack_from('<2H',s.act,56112+18*r[14]+10))/2) for r in (s.act[0x70+80*m:0xc0+80*m] for m in mv if m and m<698) if r[15] in (2,66) and r[14]<124)/6/s.pace(team,defence)
WEAKER={61:58,62:58,63:62,58:55,57:54,60:57}               # healing, one step down
def softer(m):
    """The next weaker move of the same kind, or a plain attack."""
    f=next((f for f in FAMILIES if m in f),(m,)); k=f.index(m); return f[k-1] if k else ATTACK
def even_out(j,p,q,at,old,new,x,y,L,threat,boss=False,turns=(1,1),want=None):
    """Monster record(s) y, now standing where x stood, get HP, attack and moves that make them the threat x was. Returns (HP factor, attack before, after)."""
    S=lambda b,i:struct.unpack_from('<5I',b,at[i]+44); M=lambda b,i:struct.unpack_from('<6H',b,at[i]+98); t0,t1=j.team(old,L,boss),j.team(new,L,boss)
    hp0,_,_,a0,d0=S(p,x); hp,_,_,atk,df=S(q,y); lv=q[at[y]+38]; up=threat**.35; hurt=threat**.65
    ratio=j.pace(t1,df)/j.pace(t0,d0); k=(want[0] if want else hp0)*ratio**(1-LUCK if ratio>1 else 1)*up/hp; k=max(.3,min(12,k))
    if boss:                                             # a boss that heals itself as fast as it is hurt would never fall
        while (g:=j.mending(M(q,y),t1,df)*turns[1])>.45 and set(M(q,y))&set(WEAKER): struct.pack_into('<6H',q,at[y]+98,*[WEAKER.get(m,m) for m in M(q,y)])
        k*=max(.5,1-g)/max(.5,1-j.mending(M(p,x),t0,d0)*turns[0])
    hp2=max(1,min(60000,round(hp*k)))
    goal=(want[1] if want else sum(j.harm(M(p,x),a0,p[at[x]+38],hp0,t0))*turns[0])*hurt/turns[1]; soft=sum(x[2]/max(1,x[1]) for x in t1)/sum(x[2]/max(1,x[1]) for x in t0); goal*=soft**LUCK
    mv=list(M(q,y))
    for _ in range(24):                                  # spells and breaths alone may not do more than the place allows
        fix=[j.wounds(m,atk,lv,hp2,t1)[1] for m in mv]
        if sum(fix)/6*j.tension(mv)<=goal*.8 or max(fix)<=.02: break
        w=max(range(6),key=lambda n:fix[n]); mv=[softer(m) if m==mv[w] else m for m in mv]
    most=max(.3,min(.6,1.25*j.blow(a0,t0,M(p,x))))*min(1.4,max(.8,threat**.5)); lo,hi=max(1,a0*.35),max(8,a0*3.5)      # no single hit far beyond what the place was used to
    tense=j.tension(mv)**.7 or 1
    for _ in range(24):
        mid=(lo+hi)/2
        if sum(j.harm(mv,mid,lv,hp2,t1))<goal and j.blow(mid,t1,mv)*tense<most: lo=mid
        else: hi=mid
    a=round((lo+hi)/2) if atk else 0
    struct.pack_into('<I',q,at[y]+44,hp2); struct.pack_into('<I',q,at[y]+56,a); struct.pack_into('<6H',q,at[y]+98,*mv); mp=max([j.act[0x70+80*m] for m in mv if m]+[0])
    return k,atk,a

# ---- danger monsters: now and then a roaming monster keeps its own, far higher strength. In a tile, slots 0-4 make mixed groups and slots 5-9 groups of
# one species; byte 0 is the weight in the draw, byte 1 of slots 5-9 picks the group size (0: always one). A danger monster only gets one slot of the second kind.
DANGER_FROM=7; DANGER_CHANCE=.04; DANGER_AREAS=.25       # lowest area level; chance per fight where one lives; share of encounter areas that may have one
def roll_danger(disc,p0,p,tile,to,rng):
    _,_,at,slots,sets,wild,_=monster_data(disc); H=lambda b,o:struct.unpack_from('<H',b,o)[0]; own=lambda i:p0[at[i]+38]; here=lambda i:p[at[i]+38]; home={y:x for x,y in to.items()}
    fixed={H(tile,o) for o in sets}|METALS|AREA_MONSTERS|{HOUNDS,122,210,211}; t=bytearray(tile); q=bytearray(p); where={}; level={}
    for k in range(395):
        v=[H(tile,80+64*k+18+4*j) for j in range(10) if tile[80+64*k+16+4*j]]; v=[p0[at[home.get(i,i)]+38] for i in v if i in at]
        if v: level[k]=sorted(v)[len(v)//2]
    for o in slots:
        if H(tile,o) in at and tile[o-2]: where.setdefault(H(tile,o),set()).add((o-80)//64)
    fits=lambda y,k:k not in used and level[k]>=DANGER_FROM and level[k]+10<=own(y)<=level[k]+30; ok=[y for y in sorted(where) if y in home and y not in fixed]; rng.shuffle(ok); used=set(); log=[]
    for y in ok:
        live={k for k in where[y] if fits(y,k)}; plan=[]      # it stays away from the other areas its swap would bring it to
        if used&where[y] or len(live)<2*len(where[y]-live) or not live or len(used)+len(live)>DANGER_AREAS*len(level): continue
        for k in sorted(where[y]):
            a=80+64*k+16; mine=[j for j in range(10) if H(tile,a+4*j+2)==y]; rest=sum(t[a+4*j] for j in range(10) if j not in mine)+(tile[a+40] if tile[a+41]!=255 else 0)
            single=[j for j in mine if j>4]; mixed=[j for j in range(5) if j not in mine and t[a+4*j]]; w=int(rest*DANGER_CHANCE/(1-DANGER_CHANCE))
            if len(mixed)<3 or k in live and (not single or w<1): break
            plan+=[(a+4*j,w if k in live and j==single[0] else 0,0 if k in live and j==single[0] else tile[a+4*j+1]) for j in mine]
        else:
            for o,w,n in plan: t[o]=w; t[o+1]=n
            b=at[y]; used|=live
            for lo,hi in ((38,39),(44,72),(76,78),(116,117),(118,119)): q[b+lo:b+hi]=p0[b+lo:b+hi]
            struct.pack_into('<6H',q,b+98,*[CALL_SAME if 181<=m<=190 or m in (382,385,386,538) else m for m in struct.unpack_from('<6H',p0,b+98)])
            log.append((min(level[k] for k in live),y,own(y),len(live)))
    return bytes(q),bytes(t),sorted(log)

# ---- infamous monsters (ids 500-576), who wait on the map. mos_place_4: 100 rows of 32 bytes; +0 row number, +2 when (1 day, 2 night), +3 how it moves,
# +4 speed, +5 how far the Monster Arena must be (7: after the story), +16 first position, +18 number of positions, +20 monster id.
# A monster keeps its row, so recruiting and "already yours" checks still hold; it takes over when and where another one appears.
MEMO={500,556,559}                                       # Slimy Smiley, Hollow Knight, Squiggly Squiggler: Morrie asks for them, so they may only wait where nothing has to be done first
SHY={503,506,509}                                        # metal ones: tiny HP, huge exp; 509 also waits for its own story flag
def roll_infamous(disc,p,rng,fitted=True,ans=None):
    _,_,at,_,_,wild,_=monster_data(disc); o,z=disc.idx['bin_ext/mos_place_4.bin']; tab=disc.read(o,z); new=bytearray(tab); base,n=struct.unpack_from('<2I',tab,0x30); q=bytearray(p)
    ex=disc.table('btl_monster_team_ex_5.bin'); stats=bytearray(ex); H=lambda b,o:struct.unpack_from('<H',b,o)[0]
    row={H(tab,base+32*k+20):base+32*k for k in range(n) if H(tab,base+32*k+20)}; rec={H(ex,0x24+64*k):0x24+64*k for k in range(100) if 0x64+64*k<=len(ex)}
    if len(row)!=77 or set(row)-set(rec) or set(row)-set(at): sys.exit('infamous monster table is not laid out as expected')
    pool=sorted(set(row)-SHY); n0=struct.unpack_from('<I',tab,0x28)[0]
    free=lambda x:tab[row[x]+5]==0 and tab[n0+8*H(tab,row[x]+16):][:6]==b'field\0'      # no arena rank or finished story needed, and out on the map
    while True:
        to=derange(pool,rng)
        if all(free(x) for x,y in to.items() if y in MEMO): break
    lvl=lambda i:p[at[i]+38]; first={}
    for i in list(wild)+sorted(row):
        for a in struct.unpack_from('<6H',p,at[i]+98): first[a]=min(first.get(a,99),lvl(i))
    first[9]=26                                           # Kaboom, as for roaming monsters
    for x,y in to.items():                                # y now waits where x did
        a,b=row[x],row[y]; new[b+2]=tab[a+2]; new[b+5]=tab[a+5]; new[b+16:b+20]=tab[a+16:a+20]
        if fitted:
            stats[rec[y]+16:rec[y]+40]=ex[rec[x]+16:rec[x]+40]; q[at[y]+64:at[y]+72]=p[at[x]+64:at[x]+72]
            if lvl(x)<lvl(y):                             # somewhere easier than home: tone its moves down. Never up, and its teammate self shares them
                struct.pack_into('<6H',q,at[y]+98,*[fit_move(a,lvl(x),first) for a in struct.unpack_from('<6H',p,at[y]+98)])
    if ans:
        for y in sorted(set(row)-SHY):
            x=next((k for k,v in to.items() if v==y),y); k,add=ans[max(1,min(60,lvl(x)))]; o=rec[y]+16
            if fitted:
                struct.pack_into('<H',stats,o+2,max(1,min(60000,round(H(stats,o+2)*k)))); struct.pack_into('<H',stats,o+10,max(1,min(999,round(H(stats,o+10)+add))))
    return bytes(q),bytes(new),bytes(stats),sorted((tab[row[x]+5],x,y,tab[row[x]+2]) for x,y in to.items())

# ---- bosses. The story only knows battle NUMBERS (9001..), each tied to a preset group, so flags, scenes and "is it dead" checks belong to
# the slot. Whole fights change places; the slot keeps its strength and its drops. Group -> strength level used to choose fitting moves.
SOLO={33:9,35:10,37:21,42:25,45:28,52:33,54:38,56:41,57:41,60:46,64:48}         # the Lord of the Dragovians (67-69) belongs to the dragon trials, which reuse him
MINI={(32,):5,(125,):16,(39,40,41):22,(43,):24,(58,):24,(126,):28,(59,):42,(127,):42,(63,):45}
TEAM={36:17,38:21,44:28,46:31,53:38,55:39,61:46,62:47}    # bosses with helpers, summons, or partners
PHASES={267:(416,454),409:(410,455),419:(420,),425:(411,),426:(413,),430:(431,432)}
CREW={180:(418,),267:(427,),419:(490,),433:(434,)}        # story-only helpers that belong to a boss
MAINS={36:(179,),38:(180,),44:(267,),46:(419,),53:(264,265),55:(424,),61:(433,),62:(437,435,436,438)}
HIRED={36:189,55:383}                                     # call moves of tortured soul and Gemon, whose helpers are ordinary monsters
TURNS={0:1,1:1.5,2:2,3:3,4:1.5,5:2,6:1.5,7:2}             # average actions per round for +116
def derange(keys,rng,value=None):
    while True:
        v=list(keys); rng.shuffle(v)
        if value: z=neighbours(keys,value,rng,2.5); v=[z[k] for k in keys]
        if all(a!=b for a,b in zip(keys,v)): return dict(zip(keys,v))
def roll_bosses(disc,p,tile,to,rng,mode='random',strength='story',twins=None):
    """p, tile: monster and encounter tables, already randomized or not. to: roaming swaps already made. twins: dice for bosses that come as a pair."""
    p0,t0,at,slots,sets,wild,_=monster_data(disc); act0=disc.table('btl_action_def_18.bin'); act=bytearray(act0); spot=bytearray(disc.table('btl_eventinfo.bin'))
    q=bytearray(p); out=bytearray(tile); size=sizes(disc); H=lambda b,o:struct.unpack_from('<H',b,o)[0]; moves=lambda i:struct.unpack_from('<6H',p0,at[i]+98)
    stat=lambda i:struct.unpack_from('<7I',p0,at[i]+44); group=lambda g:[(H(t0,0x6310+16*g+4*j),H(t0,0x6312+16*g+4*j)) for j in range(4)]; log=[]
    owner={}; first={}                                    # gentlest level at which the game uses each move, bosses included
    for tab in (SOLO,MINI,TEAM):
        for g,L in tab.items():
            for m,_ in group(g if isinstance(g,int) else g[0]):
                if m!=65535:
                    for i in (m,)+PHASES.get(m,())+CREW.get(m,()): owner.setdefault(i,L)
    assert not set(owner)&wild-{319,378}
    for i in wild|set(owner):
        for a in moves(i): first[a]=min(first.get(a,99),p0[at[i]+38] if i in wild else owner[i])
    first[9]=26; KEEP=set(STORY_CALLS)|set(range(194,218))
    def write(i,L,level,st,rec,moves_only=False):
        o=at[i]; mv=[a if a in KEEP else ATTACK if a in RUNAWAY else fit_move(a,L,first) for a in moves(i)]
        struct.pack_into('<6H',q,o+98,*mv); mp=max([act0[0x70+80*m] for m in mv if m]+[0])
        if strength=='original': mv=[ATTACK if a in RUNAWAY else a for a in moves(i)]; mp=max([act0[0x70+80*m] for m in mv if m]+[0]); struct.pack_into('<6H',q,o+98,*mv); st=stat(i); level=p0[o+38]; rec=(p0[o+116],p0[o+118])
        st=list(st); st[1]=max(st[1],stat(i)[1],mp*3); q[o+38]=level; struct.pack_into('<7I',q,o+44,*st)
        q[o+116],q[o+118]=rec; return sum(a!=b for a,b in zip(mv,moves(i)))
    dice=random.Random(rng.random()) if strength=='wild' else None
    def swing(L): return (2**dice.uniform(-.7,.25 if L<12 else .5),2**dice.uniform(-.4,.1 if L<12 else .3)) if dice else (1,1)      # HP, attack
    def bent(st,w): st=list(st); st[0]=max(1,min(60000,round(st[0]*w[0]))); st[3]=max(1,round(st[3]*w[1])) if st[3] else 0; return st
    def loot(i,src):                                      # +72 items, +76 rates, +78 always-drop flag belong to the slot
        q[at[i]+72:at[i]+79]=p0[at[src]+72:at[src]+79] if src else bytes((0,0,0,0,7,7,0))
    def put(g,src): out[0x6310+16*g:0x6320+16*g]=t0[0x6310+16*src:0x6320+16*src]
    lead=lambda k:k if isinstance(k,int) else k[0]; where={}; double=set()
    for tab in (SOLO,MINI):                               # one boss for one boss: takes the slot's numbers exactly
        z=derange(list(tab),rng,tab.get if mode=='similar' else None)
        while strength=='original' and any(tab[x]<10 and tab[y]>28 for x,y in z.items()): z=derange(list(tab),rng,tab.get if mode=='similar' else None)      # nobody can walk around the first two
        for x,y in z.items():
            a,b=group(lead(x))[0][0],group(lead(y))[0][0]; ch=0; sw=swing(tab[x])
            for i in (b,)+PHASES.get(b,()): ch+=write(i,tab[x],p0[at[a]+38],bent(stat(a),sw),(p0[at[a]+116],p0[at[a]+118])); loot(i,a)
            for g in (x if isinstance(x,tuple) else (x,)):
                put(g,lead(y)); struct.pack_into('<H',out,0x6312+16*g,H(t0,0x6312+16*g)); where[g]=(a,b)
            pair=twins and twins.random()<.4 and all(not H(t0,0x6312+16*g) for g in (x if isinstance(x,tuple) else (x,))) and not PHASES.get(b) and not CREW.get(b) and not set(moves(b))&KEEP and not q[at[b]+78] and 2*size[b][0]<=120 and size[b][1]+2*size[b][2]<=1140      # no change of form, no helpers, no item the story counts on; three giants are too heavy: the game would leave the second one out
            if pair:
                for g in (x if isinstance(x,tuple) else (x,)): struct.pack_into('<2H',out,0x6314+16*g,b,H(out,0x6312+16*g)); double.add(g)
                o=at[b]; hp,=struct.unpack_from('<I',q,o+44); st,=struct.unpack_from('<I',q,o+56); xp=struct.unpack_from('<2I',q,o+64)
                struct.pack_into('<I',q,o+44,max(1,round(hp*.55))); struct.pack_into('<I',q,o+56,max(1,round(st*.8))); struct.pack_into('<2I',q,o+64,*(v//2 for v in xp))
            log.append((tab[x],lead(x),(a,),(b,b) if pair else (b,),ch))
    pool=[(p[at[j]+38],j) for i in sorted(wild) for j in (to.get(i,i),) if (i in to or i not in {122,210,211}) and j in wild and p[at[j]+34]!=6 and j not in METALS|AREA_MONSTERS and size[j][0]<=22 and size[j][1]<=460
          and not set(struct.unpack_from('<6H',p,at[j]+98))&(RUNAWAY|{178,179,180})]
    for x,y in derange(list(TEAM),rng,TEAM.get if mode=='similar' else None).items():
        A,B=MAINS[x],MAINS[y]; L=TEAM[x]; S=lambda G,k,f:f(stat(i)[k] for i in G); turns=lambda G:sum(TURNS[p0[at[i]+116]] for i in G)
        tri=p0[at[A[0]]+116] if len(B)==1 and len(A)==1 else 0 if len(B)>1 else 2 if len(A)<3 else 3
        now=len(B)*TURNS[tri]; r=min(1.6,turns(A)/now); hit=(1+r)/2; ch=0
        ratio=[S(A,0,sum)/S(B,0,sum),1,S(A,2,max)/S(B,2,max),S(A,3,max)/S(B,3,max)*hit,S(A,4,max)/S(B,4,max),S(A,5,sum)/S(B,5,sum),S(A,6,sum)/max(1,S(B,6,sum))]
        w=swing(L); ratio[0]*=w[0]; ratio[3]*=w[1]; lv=p0[at[A[0]]+38]; scaled=lambda i:[max(1,round(v*f)) if v or k==6 else v for k,(v,f) in enumerate(zip(stat(i),ratio))]
        for n,b in enumerate(B):
            for i in (b,)+PHASES.get(b,()):
                st=scaled(i)
                if not S(B,6,sum): st[6]=round(S(A,6,sum)/len(B))
                ch+=write(i,L,lv,st,(tri,p0[at[A[0]]+118])); loot(i,A[n] if n<len(A) else None)
            for i in CREW.get(b,()): ch+=write(i,L,lv,scaled(i),(0,p0[at[i]+118]))
        if len(A)>len(B):                                 # one boss replaces two: it carries both second items
            for i in (B[0],)+PHASES.get(B[0],()): struct.pack_into('<H',q,at[i]+72,H(p0,at[A[1]]+74)); q[at[i]+76]=p0[at[A[1]]+77]
        put(x,y); names=list(B)
        if y in HIRED:
            near=sorted((abs(l-(L-2)),j) for l,j in pool); near=[j for d,j in near if d<=max(5,near[5][0])]; u,v=rng.sample(near,2)
            o=0x70+80*HIRED[y]; struct.pack_into('<H',act,o+48,H(p0,at[u]+32)); struct.pack_into('<H',act,o+56,H(p0,at[v]+32)); names+=[u,v]
            if y==55:
                for j,m in ((0,v),(2,u)): struct.pack_into('<H',out,0x6310+16*x+4*j,m)
        where[x]=(A[0],B[0]); log.append((L,x,A,tuple(names),ch))
    n=struct.unpack_from('<I',spot,0)[0]; o=4             # fixed standing places: battle, cameras, count, then 32 bytes per monster
    for _ in range(n):
        num,cnt=struct.unpack_from('<I',spot,o)[0],struct.unpack_from('<I',spot,o+12)[0]; g=num-9001+31
        if g in where:
            a,b=where[g]; assert cnt==1 and H(spot,o+16)==a
            if g in TEAM or g in double: struct.pack_into('<I',spot,o,1)  # several may stand here: let the game line them up as usual
            else: struct.pack_into('<I',spot,o+16,b)
        o+=16+32*cnt
    return bytes(q),bytes(out),bytes(act),bytes(spot),sorted(log)

# ---- the finale. The story runs both fights as one scene (map x05i09, function 1000): battle 9035, the orbs, battle 9036, the ending. It only asks whether each fight was won.
# The shield of the first fight hangs on monster 441 and the change of form on the moves of 441-446, so whoever stands in has neither: the fight is won by winning it.
FINALE=((65,442,430,48),(66,444,443,50))                  # group, spare record (a later form nothing else uses), whose numbers it gets, strength level
def roll_finale(disc,p,mon,tile,rng,mode,judge=None,blow=None):
    """Someone else in Rhapthorne's place, twice. They are copies: the original stays wherever it is. The game goes on calling them Rhapthorne.
    judge: even_out with everything but the monsters filled in, so that a jailcat is as dangerous as he was."""
    _,t0,at,_,_,wild,_=monster_data(disc); q=bytearray(mon); out=bytearray(tile); size=sizes(disc); H=lambda b,o:struct.unpack_from('<H',b,o)[0]
    b0=disc.table('btl_monster_id_6.bin'); body=bytearray(b0); row={H(b0,k+0x68):k for k in range(0x40,len(b0)-127,128)}
    lead=[g if isinstance(g,int) else g[0] for g in (*SOLO,*MINI)]; stars={H(t0,0x6310+16*g) for g in lead}|{i for v in MAINS.values() for i in v}
    never=set(range(194,218))|set(STORY_CALLS)|set(HIRED.values())|RUNAWAY|{178,179,180}        # changes of form, calls for help, running away: a copy does something else instead
    statues={435,436,437,438}; extra={v for w in PHASES.values() for v in w}
    pool=sorted(i for i in (stars-statues-extra if mode=='bosses' else (stars|wild)-extra-METALS-AREA_MONSTERS-{122,210,211}) if p[at[i]+34]!=6 and i in size and i in row and size[i][0]<=60 and size[i][1]<=1460 and i!=430); log=[]
    if mode=='bosses': look=lambda i:b0[row[i]+0x20:row[i]+0x40].split(b'\0')[0]; common={look(i) for i in wild if i in row}; pool=[i for i in pool if look(i) not in common and look(i)[:2]!=b'en' and i!=217]      # somebody worthy: no big hammerhood, no treasure chest
    title=lambda i:mon[at[i]:at[i]+32].split(b'\0')[0]; pick=rng.sample(pool,2)
    while mode=='bosses' and title(pick[0])==title(pick[1]): pick=rng.sample(pool,2)
    act=disc.table('btl_action_def_18.bin')
    for (g,r,x,L),v in zip(FINALE,pick):
        o,a,c=at[r],at[v],at[x]; q[o:o+128]=mon[a:a+128]; struct.pack_into('<H',q,o+122,r); q[o+38]=p[c+38]; q[o+44:o+72]=p[c+44:c+72]; q[o+72:o+79]=bytes((0,0,0,0,7,7,0)); q[o+79:o+87]=p[c+79:c+87]; q[o+116]=p[c+116]; q[o+118]=p[c+118]
        mv=list(struct.unpack_from('<6H',q,o+98)); spare=[m for i in PHASES.get(v,()) for m in struct.unpack_from('<6H',mon,at[i]+98) if m not in never and m not in mv]
        struct.pack_into('<6H',q,o+98,*[(spare.pop(0) if spare else ATTACK) if m in never else m for m in mv])
        mp=max(H(act,0x70+80*m) for m in struct.unpack_from('<6H',q,o+98)); struct.pack_into('<I',q,o+48,max(struct.unpack_from('<I',q,o+48)[0],mp*3))
        if judge: judge(q,at,x,r,L,(TURNS[p[c+116]],TURNS[q[o+116]]))
        struct.pack_into('<I',q,o+56,min(struct.unpack_from('<I',q,o+56)[0],round(1.3*struct.unpack_from('<I',p,c+56)[0])))      # one that only ever hits things may not flatten a hero per swing
        if blow:                                         # its hardest blow is about his; what it loses in strength it gets back in part as HP
            top=1.1*blow(p,x,L,0); k0,=struct.unpack_from('<I',q,o+56)
            while blow(q,r,L,1)>top and struct.unpack_from('<I',q,o+56)[0]>.5*k0: struct.pack_into('<I',q,o+56,round(struct.unpack_from('<I',q,o+56)[0]*.97))
            struct.pack_into('<I',q,o+44,round(struct.unpack_from('<I',q,o+44)[0]*min(1.1,(k0/struct.unpack_from('<I',q,o+56)[0])**.6)))
        i=body[row[r]+0x68:row[r]+0x6c]; body[row[r]:row[r]+128]=b0[row[v]:row[v]+128]; body[row[r]+0x68:row[r]+0x6c]=i
        struct.pack_into('<8H',out,0x6310+16*g,r,0,*(65535,0)*3); log.append((L,x,v))
    return bytes(q),bytes(out),bytes(body),log

def hardest(j,b,at,ids,world,L):
    """the hardest single hit, as a share of the HP of whoever takes it worst (a party two levels behind)"""
    tm=j.team(world,L-2 if len(j.team(world,L-2))==len(j.team(world,L)) else L,True); out=0
    for i in {k for i in ids for k in (i,)+PHASES.get(i,())}:
        atk,=struct.unpack_from('<I',b,at[i]+56)
        for m in struct.unpack_from('<6H',b,at[i]+98):
            r=j.act[0x70+80*m:0xc0+80*m]
            if m in (153,154): out=max(out,*(atk/x[2] for x in tm))
            elif m and len(r)==80 and (m in FACTOR or r[15]==1 and r[14]==0): out=max(out,*(hit(atk,x[1])*FACTOR.get(m,1)/x[2] for x in tm))
    return out
def answer(j,disc,p,mon,tile0,tile,was,now,swaps,bosses,opt,rng):
    """Evens out every roaming monster and story boss. swaps: roaming monsters, old -> new; bosses: [(strength level, old, new)]."""
    _,_,at,_,_,wild,_=monster_data(disc); q=bytearray(mon); threat=threat_of(opt['difficulty']); lvl=lambda i:p[at[i]+38]; model=getattr(swaps,'model',{}); H=lambda b,o:struct.unpack_from('<H',b,o)[0]
    for x in sorted(wild|{HOUNDS}):
        y=swaps.get(x,x); m=model.get(x,x)
        if x in AREA_MONSTERS or y in METALS or p[at[x]+34]==6 and y==x: continue
        if x in METALS: even_out(j,p,q,at,was,now,m,y,lvl(m),threat*.6); continue      # up to eight at once
        even_out(j,p,q,at,was,now,x,y,lvl(x),threat*(.85 if lvl(x)<10 else 1)*max(.45,min(1.8,(lvl(m)/lvl(x))**1.2)))       # a stronger stand-in (wild) is more of a threat, and pays more
    if bosses is None:
        groups=[(g if isinstance(g,int) else g[0],L) for t in (SOLO,MINI,TEAM) for g,L in t.items()]; mains=lambda g:MAINS.get(g) or (H(tile0,0x6310+16*g),); bosses=[(L,mains(g),mains(g)) for g,L in groups]
    S=lambda i,o:struct.unpack_from('<I',p,at[i]+o)[0]; turns=lambda b,i:TURNS[b[at[i]+116]]
    for L,A,B in bosses:
        B=[i for i in B if i not in wild] or list(B); team=j.team(was,L,True); w=(2**rng.uniform(-.6,.4),2**rng.uniform(-.5,.3 if L>12 else 0)) if opt['boss_strength']=='wild' else (1,1)
        def bite(i): v=[sum(j.harm(struct.unpack_from('<6H',p,at[k]+98),S(k,56),p[at[k]+38],S(k,44),team)) for k in (i,)+PHASES.get(i,())]; return sum(v)/len(v)*turns(p,i)
        hp=sum(S(i,44) for i in A)*w[0]; harm=sum(bite(i) for i in A)*w[1]; whole=sum(S(i,44) for i in B)
        for b in B:
            for i in (b,)+PHASES.get(b,()): k,a0,a1=even_out(j,p,q,at,was,now,A[0],i,L,threat**.6*(1.4 if L<17 else .8 if L==28 else 1),True,(1,turns(q,i)),(hp*S(b,44)/whole,harm/len(B)))
            for i in PHASES.get(b,()): struct.pack_into('<I',q,at[i]+44,max(1,min(60000,round(struct.unpack_from('<I',q,at[b]+44)[0]*S(i,44)/S(b,44)))))      # a boss that changes form keeps one HP pool
            for i in CREW.get(b,()):
                o=at[i]; struct.pack_into('<I',q,o+44,max(1,min(60000,round(struct.unpack_from('<I',q,o+44)[0]*k)))); struct.pack_into('<I',q,o+56,max(1,round(struct.unpack_from('<I',q,o+56)[0]*a1/max(1,a0))))
    bare=lambda w:(w[0],[],w[2]); w0,w1=bare(was),bare(now)            # a party that found and bought nothing, two levels behind: an early boss may not be a wall for it
    def toll(b,ids,world,L):
        tm=j.team(world,L-2 if len(j.team(world,L-2))==len(j.team(world,L)) else L,True); one=lambda i:sum(j.harm(struct.unpack_from('<6H',b,at[i]+98),struct.unpack_from('<I',b,at[i]+56)[0],b[at[i]+38],struct.unpack_from('<I',b,at[i]+44)[0],tm))*TURNS[b[at[i]+116]]; hit_=sum(max(one(k) for k in (i,)+PHASES.get(i,())) for i in ids)      # its worst form counts
        return sum(struct.unpack_from('<I',b,at[i]+44)[0]/j.pace(tm,struct.unpack_from('<I',b,at[i]+60)[0]) for i in ids)*hit_     # rounds to win / rounds to lose
    crush=lambda b,ids,world,L: hardest(j,b,at,ids,world,L)
    for L,A,B in bosses:
        if L>25: continue
        most=toll(p,A,w0,L)*(1.15 if L<=14 else 1.5)*max(1,threat)**.5; all_=[k for i in B if i not in wild for k in (i,)+PHASES.get(i,())]; B=[i for i in B if i not in wild] or list(B)
        cap=min(1,max(.9,crush(p,A,w0,L))*max(1,threat)**.25)                   # nobody in good health may drop from one blow, unless the original did that too
        for _ in range(60):
            if crush(q,B,w1,L)<=cap: break
            for i in all_ or B: v,=struct.unpack_from('<I',q,at[i]+56); struct.pack_into('<I',q,at[i]+56,max(1,round(v*.965)))
        for _ in range(40):
            if toll(q,B,w1,L)<=most: break
            for i in all_ or B:
                for o,least in ((44,1),(56,1)): v,=struct.unpack_from('<I',q,at[i]+o); struct.pack_into('<I',q,at[i]+o,max(least,round(v*.965)) if v else 0)
    ans={}
    for L in range(1,61):
        a,b=j.team(was,L),j.team(now,L); near=sorted((abs(lvl(i)-L),S(i,60)) for i in wild-METALS)[:15]; D=sum(v for _,v in near)/15
        ans[L]=(j.pace(b,D)/j.pace(a,D),sum(y[1]-x[1] for x,y in zip(a,b))/len(a)/2)
    return bytes(q),ans

ELF=0xaf000; NAMES=ELF+0x3c77b0-0x100000+0x180; SPARE=ELF+0x2d2830   # program file in the ISO; table choosing the victory text; unused comment
# ---------------------------------------------------------------- townsfolk
FOLK='event/villager/disposition/'; CAST=0x397094; CAST_N=316; EXE=0x100000-0x180      # who looks like what: 16-byte records in the program, each starting with the address of a file name
PLACE=re.compile(rb'^(DISPOSITION\s+)(-?\d+)\s*,\s*(\d+)\s*,([^;\r\n]*);',re.M)
def members(b):
    """A Level-5 archive as {name: bytes}."""
    out={}; q=0
    while q+80<=len(b) and b[q]:
        h,l,n=struct.unpack_from('<III',b,q+64); out[b[q:q+64].split(b'\0')[0].decode('latin1')]=b[q+h:q+h+l]
        if n<=0: break
        q+=n
    return out
def cast(disc):
    """{model number: (file, size, set of the animations it knows, how much room it takes up)}"""
    exe=disc.read(ELF,2960032); out={}; bulk=re.compile(rb'BODY_SIZE\s+[\d.]+,\s*([\d.]+)')
    for k in range(CAST_N):
        a,=struct.unpack_from('<I',exe,CAST-EXE+16*k); n=exe[a-EXE:a-EXE+40].split(b'\0')[0].decode('latin1').lower()
        if n not in disc.idx: continue
        o,z=disc.idx[n]; t=members(disc.read(o,z)).get('info.cfg',b''); w=bulk.search(t); out[k]=(n,z,frozenset(re.findall(r'^\s*KEY\s+"([^"]*)"',t.decode('cp932','replace'),re.M)),float(w[1]) if w else 0)
    return out
STAND,WALK='立ち','歩き'
BEASTS={'gigantesu','berserker','jinmenju','samayoroi','a_ku','o_ku','babysatan','oomedama','baku','bostol','hoimisura','doroningyo','sraim','mp001'}
def monster_like(n): return re.match(r'chara/(en|b\d|rg|a\d)',n) is not None or n[6:-4] in BEASTS
def roll_folk(disc,rng,mode):
    """The people in towns and houses trade looks. A look is the whole character: body, clothes and how it moves; words and places stay.
    Everyone who looks alike in a place still does (and the people who were turned into plants stay plants), and no scene needs more memory for its people than it did."""
    who=cast(disc); pool=[k for k,(n,z,keys,wide) in who.items() if {STAND,WALK}<=keys and wide<=15 and 'kage' not in n and 'shitai' not in n and n!='chara/baku.chr' and (mode=='anyone' or not monster_like(n))]; tiny={k for k in pool if who[k][0] in ('chara/c007a.chr','chara/sraim.chr')}; patches=[]; log=[]
    for f in sorted(n for n in disc.idx if n.startswith(FOLK)):
        o,z=disc.idx[f]; t=disc.read(o,z); scenes=[]; free=set(); fixed=set(); still=set()
        for part in re.split(rb'(?=PROGRESS)',t):
            here=set()
            for m in PLACE.finditer(part):
                k=int(m[3]); rest=m[4].split(b','); here.add(k)
                if len(rest)>=8 and rest[-3].strip()==b'0': still.add(k)          # may be behind a counter
                if len(rest)>=8 and rest[0].strip()==b'0' and rest[-2].strip()==b'""' and k in who and STAND in who[k][2]: free.add(k)
                else: fixed.add(k)
            if here: scenes.append(here)
        free-=fixed
        if not free: continue
        size=lambda k:who[k][1] if k in who else 0; to={}
        for _ in range(400):                             # draw looks until every scene fits
            ks=sorted(free); to=dict(zip(ks,rng.sample([k for k in pool if k not in fixed],len(ks))))
            if any(to[k] in tiny for k in still if k in to): continue
            for _ in range(60):
                over=[sc for sc in scenes if sum(size(to.get(k,k)) for k in sc)>sum(size(k) for k in sc)]
                if not over: break
                sc=rng.choice(over); k=max((k for k in sc if k in to),key=lambda k:size(to[k])); small=[x for x in pool if size(x)<size(to[k]) and x not in fixed and x not in to.values() and not (x in tiny and k in still)]
                if not small: break
                to[k]=rng.choice(small)
            else: continue
            if not over: break
        else: continue                                   # nothing fits: this place keeps its people
        new=PLACE.sub(lambda m:b'%s%s,%d,%s;'%(m[1],m[2],to.get(int(m[3]),int(m[3])),m[4]),t)
        if len(new)>len(t): new=new.replace(b', ',b',')
        assert len(new)<=len(t),f
        patches.append((o,new+b'\n'*(len(t)-len(new)))); log+=[(f[len(FOLK):-4],who[a][0],who[b][0]) for a,b in sorted(to.items())]
    return patches,log

INDEX2=(0x423800,87092); SONGS=[k for k in range(3,46) if k!=35]       # contents of the archive with the recordings; not the title, the ending and the jingles
def roll_music(disc,rng):
    """Songs trade places: their names in the archive's table of contents swap where they point. Entry: u64 = name 18 bits, start sector 22 bits, size/16 24 bits."""
    raw=disc.read(*INDEX2); at,=struct.unpack_from('<I',raw,40); spot={n:at+8*i for i,(n,_,_) in enumerate(HD6(raw).files)}; out=[]; log=[]
    for k,j in zip(SONGS,rng.sample(SONGS,len(SONGS))):
        if k==j: continue
        a,b=(spot[f'wav/bgm/bg_{x:03}.mwv'] for x in (k,j)); u,v=(struct.unpack_from('<Q',raw,x)[0] for x in (a,b)); out.append((INDEX2[0]+a,struct.pack('<Q',u&0x3ffff|v&~0x3ffff))); log.append((k,j))
    t=disc.read(*disc.idx['dbg/dbgsnd_1.txt']).decode('cp932','replace').split('\r\n'); name={t[i]:t[i+1].strip() for i in range(0,len(t)-1,2)}; return out,[(name.get(f'@{a}',a),name.get(f'@{b}',b)) for a,b in log]

BODY=re.compile(rb'BODY_SIZE\s+([\d.]+),\s*([\d.]+)'); SCALE=re.compile(rb'(\n[ \t]*SCALE[ \t]+)1\.00([ \t]*,[ \t]*)1\.00([ \t]*,[ \t]*)1\.00')
def roll_sizes(disc,rng,mode):
    """Giants and dwarves: a model's own drawing scale. How much room it takes up is a separate number and stays, so nobody can block a way."""
    who=cast(disc); folk={n for n,*_ in who.values() if not n.startswith('chara/c')}; out=[]; log=[]; base=rng.random()     # chara/c...: the heroes and their company
    for n in sorted(n for n in disc.idx if n.startswith('chara/') and n.endswith('.chr')):
        beast=re.match(r'chara/(en|b)\d',n) is not None or n[6:-4] in BEASTS
        if not (beast and mode!='people' or n in folk and not beast and mode!='monsters'): continue
        r=random.Random(f'{base}:'+re.match(r'chara/(\D+\d*)',n)[1]); x=r.random(); f=r.uniform(.45,.65) if x<.2 else r.uniform(1.5,2) if x>.8 else r.uniform(.75,1.35)
        o,z=disc.idx[n]; b=disc.read(o,z); at=b.find(b'BODY_SIZE'); m=SCALE.search(b); w=BODY.match(b,at) if at>=0 else None
        if not m or not w: continue
        high,wide=float(w[1]),float(w[2])
        if not beast: f=min(max(f,.6),1.5)
        if high: f=max(min(f,max(1,45/high),max(1,32/wide) if wide else 9),min(1,4/high))           # nothing gets lost in the grass or fills the screen
        if f'{f:.2f}'=='1.00': continue
        out.append((o+m.start(),m[1]+b'%.2f'%f+m[2]+b'%.2f'%f+m[3]+b'%.2f'%f)); log.append((n[6:-4],f))
    return out,log

def palettes(b):
    """Places of the colour tables (offset, length) in a model file: 32-bit palettes of its TIM2 pictures"""
    at=b.find(b'TIM2'); out=[]
    while at>=0:
        many=struct.unpack_from('<H',b,at+6)[0]; o=at+16
        if b[at+4] in (3,4) and 0<many<9:
            for _ in range(many):
                if o+48>len(b): break
                _,clut,image,head,n,_,_,kind,deep=struct.unpack_from('<3I2H4B',b,o)
                if clut and kind&63==3 and deep in (4,5) and clut==4*n and o+head+image+clut<=len(b): out.append((o+head+image,clut))
                o+=head+image+clut                    # the total in the header is often too large
        at=b.find(b'TIM2',max(o,at+4))
    return out
def turn_colours(b,angle):
    """Turns every colour (R G B A) round the colour circle; black, grey and white stay, and so does the brightness."""
    c,s=math.cos(angle),math.sin(angle); k=(1-c)/3; w=s/3**.5; out=bytearray(b); m=((c+k,k-w,k+w),(k+w,c+k,k-w),(k-w,k+w,c+k))
    for o in range(0,len(b),4):
        x,y,z=b[o:o+3]
        for j,(p,q,r) in enumerate(m): out[o+j]=max(0,min(255,round(p*x+q*y+r*z)))
    return bytes(out)
def roll_colours(disc,rng,mode):
    """Monsters in new colours: one turn of the colour circle for each model. People and heroes stay as they are: recoloured models lose HD texture packs."""
    out=[]; log=[]; base=rng.random(); done={}
    for n in sorted(n for n in disc.idx if n.startswith('chara/') and n.endswith(('.chr','.pak'))):
        name=n[6:-4]; beast=re.match(r'(en|b)\d',name) is not None or name in BEASTS;
        if not beast: continue
        key=name; turn=random.Random(f'{base}:{key}').uniform(50,310); o,z=disc.idx[n]; b=disc.read(o,z); spots=palettes(b)
        for a,l in spots: out.append((o+a,turn_colours(b[a:a+l],math.radians(turn))))
        if spots and key not in done: done[key]=1; log.append((key,turn))
    return out,log

# Rooms that may move behind another door. All their ways out say "back to where you came from", and neither the room nor anyone in it has a part in the story.
ROOMS={'inn':'c02i01 m03i01 m04i01 m06i02 m08i03 x01i01','well':'m01i10 m02i06 m04i16 m05i13',
 'shop':'m01i04 m04i04 m04i05 m05i04 m07i01 m08i04 m08i05 m08i06 m11i03 m12i01',
 'house':'c02i03 c02i04 c03i04 c03i07 m01i05 m01i06 m01i08 m02i02 m02i04 m04i08 m04i11 m04i12 m04i14 m04i15 m05i03 m05i05 m05i06 m07i02 m07i04 m07i05 m08i08 m08i09 m08i10 m08i11 m08i12 m08i14 m12i02 m12i04 m12i05 x01i03 x01i04 x01i05 x01i06'}
DOOR=re.compile(rb'(FUNC_EVENT_DATA "event",0,200,)(\d+)(,\d+,\d+,")(\w+)(",[^;]*;\s*FUNC_POS )')
def door_files(disc): return {n.rsplit('/',1)[1][:-4]:n for n in disc.idx if n.startswith('map/') and n.endswith('.map')}
def roll_doors(disc,rng,mode):
    """Swap what is behind doors. A door names a room and which of that room's doors you come in by; the room itself sends you back out where you came from, so only the outside changes.
    Rooms with two front doors trade with each other, and wells with wells. Returns (patches, {room: the room whose place it took}, log)."""
    kind={r:k for k,v in ROOMS.items() for r in v.split()}; text={}; doors={}
    for m,n in door_files(disc).items():
        o,z=disc.idx[n]; t=disc.read(o,z)
        for x in DOOR.finditer(t):
            r=x[4].decode()
            if r in kind: text[m]=(o,t); doors.setdefault(r,[]).append((m,x.start(2),int(x[2])))
    nums={r:sorted({k for *_,k in v}) for r,v in doors.items()}; pots={}
    for r in sorted(doors): pots.setdefault((len(nums[r]),kind[r] if mode=='similar' or kind[r]=='well' else ''),[]).append(r)
    behind={}
    for v in pots.values(): behind.update(zip(v,rng.sample(v,len(v))))
    edits={}
    for r,q in behind.items():
        for m,at,k in doors[r]:
            if q!=r: edits.setdefault(m,{})[at]=(q,nums[q][nums[r].index(k)])
    patches=[]
    for m,e in sorted(edits.items()):
        o,t=text[m]
        def one(x):
            if x.start(2) not in e: return x[0]
            q,k=e[x.start(2)]; return b'%s%d%s%s%s'%(x[1],k,x[3],q.encode(),x[5])
        new=DOOR.sub(one,t); extra=len(new)-len(t)
        while extra>0:                                 # a longer door number: drop a few of the tabs that indent the text
            i=new.rindex(b'\n\t\t'); new=new[:i+1]+new[i+2:]; extra-=1
        patches.append((o,new+b'\n'*(len(t)-len(new))))
    return patches,{q:r for r,q in behind.items() if q!=r},[(doors[r][0][0],r,q) for r,q in sorted(behind.items()) if q!=r]

def patch_program(disc,words):
    """Patches for the program file {address: instruction}. Its XOR checksum is kept the same, because emulators use it to recognise the game."""
    out=[]; fix=0
    for a,w in words.items(): old,=struct.unpack('<I',disc.read(ELF+a-EXE,4)); fix^=old^w; out.append((ELF+a-EXE,struct.pack('<I',w)))
    return out,fix
CAVE=0x11c720; ROOM=0x60000    # unused library code in the program; bytes set aside for a visited room's lines
def door_code():
    """The game loads what people say (and which innkeeper or shopkeeper they are) once per town, so somebody met behind another town's door would speak the wrong lines.
    Teach the routines that walk in and out of a room to ask the town loader's own question - does the new place belong to another town? - and to load that town's lines.
    They go in a block that is set aside behind the lines of the town outside."""
    V0,V1,A0,A1,A2,T0,S0,S1,S2,S3,GP,SP,RA=2,3,4,5,6,8,16,17,18,19,28,29,31
    I=lambda op,rs,rt,im:op<<26|rs<<21|rt<<16|im&0xffff
    R=lambda rs,rt,rd,fn:rs<<21|rt<<16|rd<<11|fn
    jal=lambda a:3<<26|a>>2; j=lambda a:2<<26|a>>2; mv=lambda d,s:R(s,0,d,0x2d); lw=lambda t,at,s:I(35,s,t,at); sw=lambda t,at,s:I(43,s,t,at); ld=lambda t,at,s:I(55,s,t,at); sd=lambda t,at,s:I(63,s,t,at); add=lambda t,s,k:I(9,s,t,k)
    block=lambda scene,at:[lw(V0,at,scene),add(V1,0,0x58),R(V0,V1,0,0x18),R(0,0,V0,0x12),0,0,R(V0,scene,V0,0x21)]    # v0 = the scene's memory block number (at)
    aside=block(A0,0x5384)+[lw(V1,0x64,V0),add(V1,V1,ROOM>>4),j(0x16cbb0),sw(V1,0x64,V0)]                              # town loaded: used += ROOM, then go on to open the next block
    swap=[add(SP,SP,-0x140),sd(RA,0x110,SP),sd(S0,0x118,SP),sd(S1,0x120,SP),mv(S0,A0),mv(S1,A1),sd(A2,0x128,SP),       # swap(scene, new place, old place)
     jal(0x18ffc0),mv(A0,A2),'z',0,lw(V0,0x20,V0),0,'z',0,                                                             # came from a place without lines of its own
     mv(A0,S1),add(A1,SP,0x10),jal(0x18f680),ld(A2,0x128,SP),add(V1,0,1),'n',0]                                        # same town, or a place without lines
    swap+=block(S0,0x5388)+[lw(T0,0x60,V0),I(15,0,V1,ROOM>>16),R(T0,V1,T0,0x23)]                                        # the bytes set aside end where the next block starts
    swap+=[I(31,T0,0,k) for k in range(0,0x60,16)]+[add(V1,T0,0x60),sw(V1,0x28,T0),I(13,0,V1,(ROOM>>4)-6),sw(V1,0x30,T0),sw(V1,0x34,T0)]   # an empty memory block
    swap+=[mv(A0,S0),mv(A1,T0),jal(0x192810),add(A2,SP,0x10)]                                                          # load the lines into it
    swap=[I(4,V0,0,len(swap)-k-1) if x=='z' else I(5,V0,V1,len(swap)-k-1) if x=='n' else x for k,x in enumerate(swap)]+[ld(RA,0x110,SP),ld(S0,0x118,SP),ld(S1,0x120,SP),R(RA,0,0,8),add(SP,SP,0x140)]
    at=CAVE+4*len(aside)
    enter=[add(SP,SP,-32),sd(RA,16,SP),jal(0x183720),0,mv(A0,S0),mv(A1,S2),mv(A2,S1),ld(RA,16,SP),j(at),add(SP,SP,32)]
    leave=[add(SP,SP,-32),sd(RA,16,SP),lw(V0,-0x6e00,GP),jal(0x190c90),sd(V0,0,SP),mv(A0,S3),lw(A1,-0x6e04,GP),ld(A2,0,SP),ld(RA,16,SP),j(at),add(SP,SP,32)]   # gp-0x6e00: the room, or -1; gp-0x6e04: the town
    # People turn up according to their own town's story; before its first scene a room would be empty and its shop closed. Rooms (never towns) then use the first scene listed.
    CTX,B=A1,S0; T=A0
    early=[lw(CTX,-0x6c60,GP),0,lw(T,0x14,CTX),0,I(5,T,0,10),lw(T,-0x6e00,GP),0,I(6,T,0,7),sw(V1,0x14,CTX),lw(T,0,CTX),0,R(T,B,T,0x2a),I(4,T,0,2),0,sw(B,0,CTX),j(0x1d6520),add(V1,0,1)]
    T3=11; words=[lw(V0,-0x6e00,GP),0,I(6,V0,0,11),lw(V1,4,T3),0,I(4,V1,0,8),0,lw(V1,4,V1),0,R(A2,V1,V0,0x2a),I(4,V0,0,2),0,mv(A2,V1),0,j(0x1b16a4),lw(A0,8,T3)]     # the same for what they say
    code=aside+swap+enter+leave+early+words; e=at+4*len(swap); l=e+4*len(enter); f=l+4*len(leave); g=f+4*len(early); w={CAVE+4*k:x for k,x in enumerate(code)}
    w.update({0x340b98:jal(CAVE),0x340058:jal(e),0x17d224:jal(l),0x17dfbc:jal(l),0x1d6518:j(f),0x1b169c:j(g)}); return w

WARP=0x11ce40; WARPS=(0x11ead0-WARP-0x1e0)//20      # more unused library code: where the load zone table goes, and how many entries fit
def warp_code(table):
    """Load zones that lead somewhere else. table: [(map, door number, map or world tile it led to), (map or tile, door number, town, room)].
    All walking from map to map goes through one script command, and the map one arrives in looks up which map and door one came from to know where to stand.
    So swap the destination there, and let the new place believe one came in the usual way: from (town, room), through that door number."""
    V0,V1,A0,A1,A2,A3,T0,T1,T2,S0,S1,GP,SP,RA=2,3,4,5,6,7,8,9,10,16,17,28,29,31
    I=lambda op,rs,rt,im:op<<26|rs<<21|rt<<16|im&0xffff
    R=lambda rs,rt,rd,fn:rs<<21|rt<<16|rd<<11|fn
    jal=lambda a:3<<26|a>>2; j=lambda a:2<<26|a>>2; mv=lambda d,s:R(s,0,d,0x2d); lw=lambda t,at,s:I(35,s,t,at); sw=lambda t,at,s:I(43,s,t,at); ld=lambda t,at,s:I(55,s,t,at); sd=lambda t,at,s:I(63,s,t,at); add=lambda t,s,k:I(9,s,t,k); lui=lambda t,k:I(15,0,t,k); lhu=lambda t,at,s:I(37,s,t,at); lh=lambda t,at,s:I(33,s,t,at); sh=lambda t,at,s:I(41,s,t,at)
    beq=lambda a,b,l:('b',4,a,b,l); bne=lambda a,b,l:('b',5,a,b,l)
    F=WARP; T=WARP+0x1e0; hi=F+0x8000>>16; lo=F-(hi<<16); assert len(table)<=WARPS
    src=['fake',0xffffffff,0xffffffff,0xffffffff,0,                                                                      # where one arrived last through a changed load zone, town and room it believes in
     'go',add(SP,SP,-0x30),sd(RA,0,SP),sd(S0,8,SP),jal(0x135780),mv(S0,A1),                                              # (the replaced instruction: note the destination)
     lui(T0,hi),add(V1,0,-1),sw(V1,lo,T0),add(V0,0,100),bne(S1,V0,'out'),0,jal(0x1820b0),0,beq(V0,0,'out'),sd(V0,16,SP), # only plain walking; story scenes keep their place
     jal(0x18fd00),mv(A0,S0),ld(A0,16,SP),lhu(A2,0x158,A0),lw(A1,-0x6e00,GP),I(1,A1,1,2),0,lw(A1,-0x6e04,GP),             # v0: number of the destination, a1: this map, a2: door number
     lui(A3,T+0x8000>>16),add(A3,A3,T-(T+0x8000>>16<<16)),
     'next',lhu(V1,0,A3),I(13,0,T0,0xffff),beq(V1,T0,'out'),0,bne(V1,A1,'more'),lhu(T0,2,A3),bne(T0,A2,'more'),lhu(T0,4,A3),bne(T0,V0,'more'),0,
     lhu(T0,6,A3),sh(T0,0x158,A0),lui(T1,hi),lh(T0,8,A3),sw(T0,lo+4,T1),lh(T0,10,A3),sw(T0,lo+8,T1),
     lui(A0,0x41),add(A0,A0,0x1af8),add(A1,A3,12),jal(0x135780),sd(A1,24,SP),jal(0x18fd00),ld(A0,24,SP),lui(T1,hi),beq(0,0,'out'),sw(V0,lo,T1),
     'more',beq(0,0,'next'),add(A3,A3,20),
     'out',ld(RA,0,SP),ld(S0,8,SP),R(RA,0,0,8),add(SP,SP,0x30),
     'prev',lw(A2,-0x6e00,GP),I(1,A2,1,2),0,lw(A2,-0x6e04,GP),lui(T0,hi),add(T0,T0,lo),lw(T1,0,T0),beq(T1,A2,'store'),    # "which town / room was I in before?" (v1: 4 or 8)
     R(T0,V1,T2,0x2d),lw(T1,-0x6d24,GP),add(T0,0,4),beq(V1,T0,'store'),add(T2,T1,0x53a0),add(T2,T1,0x539c),
     'store',lw(A1,0,T2),lw(V1,0,A0),add(V0,0,3),bne(V1,V0,'end'),lw(V0,4,A0),sw(A1,4,V0),
     'end',R(RA,0,0,8),add(V0,0,1),
     'step',add(T0,0,7),add(T2,0,map_number('m05i01')),beq(0,0,'early'),add(V0,0,99),       # "how far is chapter 7?" and "was that scene seen?", asked in two places that would play their scene
     'flag',add(T0,0,32),add(T2,0,map_number('s09')),add(V0,0,1),                                                        # for whoever comes by before chapter 7: they get to hear it is over
     'early',bne(A1,T0,'ask'),lw(T1,0,A0),I(10,T1,T1,7),beq(T1,0,'ask'),lw(T0,-0x6e00,GP),I(1,T0,1,2),0,lw(T0,-0x6e04,GP),bne(T0,T2,'ask'),0,R(RA,0,0,8),0,
     'ask',add(T1,0,1),beq(V0,T1,'askflag'),0,j(0x300f30),0,
     'askflag',j(0x300eb0),0]
    at={}; code=[]
    for x in src:
        if isinstance(x,str): at[x]=WARP+4*len(code)
        else: code.append(x)
    code=[I(x[1],x[2],x[3],(at[x[4]]-(WARP+4*k)-4)//4) if isinstance(x,tuple) else x for k,x in enumerate(code)]; assert len(code)*4<=0x1e0,len(code)*4
    w={WARP+4*k:x for k,x in enumerate(code)}; num=map_number
    data=b''.join(struct.pack('<4H2h8s',num(m),d,num(t),d2,num(town),num(room) if room else -1,t2.encode()) for (m,d,t),(t2,d2,town,room) in table)+b'\xff'*4
    w.update({T+4*k:x for k,(x,) in enumerate(struct.iter_unpack('<I',data))})
    w.update({0x1cf584:jal(at['go']),0x1ccb70:j(at['prev']),0x1ccb74:add(V1,0,4),0x1ccba0:j(at['prev']),0x1ccba4:add(V1,0,8),0x1b95ec:jal(at['step']),0x1b96dc:jal(at['flag'])}); return w
MAPNO={}
def map_number(name): return 27 if name==27 or re.match(r'[a-wA-W]_\d',name) else MAPNO[name]
def number_maps(disc):
    o,z=disc.idx['map/map10_1.cfg']; MAPNO.clear(); MAPNO.update({a:k for k,a in reversed(list(enumerate(re.findall(r'^M "([^"]*)"',disc.read(o,z).decode('latin1'),re.M))))})

# ---------------------------------------------------------------- load zones
# every way between the world map and a place that may be moved: part of the world, map, number of the way out, number of the way in, where it comes out
ZONES='''A:m01:1:1:d_22 A:m01:2:2:d_22 A:s18i01:1:1:f_22 A:d01:1:1:f_22 B:m02:1:1:g_24 B:t01:1:1:g_26 B:m03:1:1:j_22 C:x02:1:1:l_17 C:x02:2:2:l_17
 C:m06:1:1:m_17 C:m06:2:2:n_17 C:d05i01:1:1:m_18 C:c02:1:1:m_25 C:s02i01:1:1:n_22 C:s02i02:2:2:n_22 C:s31i01:1:1:p_24 C:d03:1:1:r_20 C:m04:1:1:r_22
 C:d02i01:1:1:p_23 C:s05:1:1:t_20 C:c04i01:1:1:j_17 C:c04i01:2:2:j_17 D:s28i01:2:1:f_17 D:s13i01:1:1:i_20 E:s25i01:1:1:f_06 E:m05:1:1:h_04 E:s24:2:2:i_03
 E:r02i01:1:1:j_08 E:s09:1:1:m_03 E:s08i01:5:5:m_03 E:s29i01:1:1:p_04 E:d06:2:2:q_06 F:d08:1:1:F_10 F:s30i01:2:1:f_12 F:t03:1:1:h_12 F:m08:18:18:i_09
 G:d08:2:2:F_10_a G:m09i01:1:1:d_09 G:s14:1:1:e_10 X:x03:2:2:c_03'''.split()
STAIRS='d01_05:2:d01_04:2 d02i01:2:d02:2 d02:5:s03:5 d06:1:d06i01:1 d10i01:2:d10i02:2 d10i02:3:d10i03:3 d10i03:4:d10i04:4 t01i03:1:t01i07:1'.split()
# how the parts of the world and the insides of places hang together, and from which step of the story one can count on it
NEVER=(99,0); JOINED=[('A','B',(1,7)),('B','C',(2,11)),('m03','C',(2,11)),('C','D',(6,0)),('C','E',(7,0)),('B','E',(7,0)),('C','X',(7,0)),('E','F',(12,0)),('d08:1','d08:2',(12,10)),('F','G',(14,6)),('A','G',(14,6)),
 ('d01:1','d01_05:2',(1,0)),('t01:1','t01i03:1',(2,4)),('d06:2','d06:1',(7,4)),('d10i01:2','G',(13,0)),('d10i02:2','d10i02:3',(13,0)),('d10i03:3','d10i03:4',(13,0)),('c04i01:1','c04i01:2',NEVER)]
APART={'d08','d01','d01_05','d06','d10i01','d10i02','d10i03','c04i01'}          # places where one end cannot simply walk to the other
SAFE={'m01','m02','m03','m04','m05','m06','m08','x02','c02','s14','s24','s18i01','s02i01','s02i02','s31i01','s28i01','s13i01','s25i01','r02i01','s08i01','s29i01','s30i01','s09','A','B'}   # nothing attacks here
def zones():
    """Two ends for every load zone. end: (node it belongs to, table key when one leaves here, how one arrives here, text for the list, part of the world that Zoom and Evac lead to)"""
    ends=[]; pair=[]; node=lambda m,k: f'{m}:{k}' if m in APART else 't01:1' if m=='t01' else 't01i03:1' if m=='t01i03' else m
    for z in ZONES:
        r,m,out,into,tile=z.split(':'); out,into=int(out),int(into); pair.append((len(ends),len(ends)+1))
        ends+=[(r,(27,into,m),(tile,out,m,None),(m,'outside'),r),(node(m,out),(m,out,27),(m,into,27,None),(m,'inside'),r)]
    land={m.split(':')[0]:l for l,m in ((z[0],z[2:]) for z in ZONES)}
    for z in STAIRS:
        a,i,b,j=z.split(':'); i,j=int(i),int(j); l='G' if a[:3]=='d10' else 'B' if a[:3]=='t01' else land.get(a) or land[a[:3]] if a!='d02' else 'C'; pair.append((len(ends),len(ends)+1))
        for m,k,n,q in ((a,i,b,j),(b,j,a,i)): ends.append((node(m,k),(m,k,n),(m,q)+came(n),(m,'on the way to '+n),l))
    return ends,pair
def came(n):
    """the town and the room a map believes one comes from"""
    return (n[:3],n) if re.match(r'\w\d\di',n) and n[:3] in MAPNO else (n,None)
class Routes:
    """Where can one get to, at which point of the story, when the load zones lead there and there?"""
    def __init__(s):
        s.ends,s.pair=zones(); s.id={}; k=lambda n: s.id.setdefault(n,len(s.id))
        s.node=[k(e[0]) for e in s.ends]; s.land=[k(e[4]) for e in s.ends]; s.joined=[(k(a),k(b),t) for a,b,t in JOINED]; s.maybe=[(k(a),k(b)) for a,b,t in JOINED if ':' in a and t!=(1,0)];       # maybe: inside one place, where one might get through sooner than expected
        s.times=sorted({(1,0)}|{t for *_,t in JOINED if t!=NEVER}); s.home=k('A')
        s.lands={}                                         # node -> the land one ends up in after Zoom or Evac
        for n,l in zip(s.node,s.land): s.lands.setdefault(n,l)
        s.safe=[n in SAFE or n in ('d01:1','d01_05:2') for n in s.id]; s.goal=[s.id[x] for x in ('m01','d01:1','d01_04')]; s.need=[s.reach(s.pair,t) for t in s.times]
        if not s.fine(s.pair): sys.exit('the untouched world does not pass its own check')
    def reach(s,pair,t,loose=(),only=None,start=None,stop=None):
        near=[[] for _ in s.id]
        for a,b in [(s.node[a],s.node[b]) for a,b in pair]+[(a,b) for a,b,q in s.joined if q<=t or (a,b) in loose]:
            if only is None or only[a] and only[b]: near[a].append(b); near[b].append(a)
        seen={s.home if start is None else start}; todo=list(seen)
        while todo:
            n=todo.pop()
            if n==stop: continue
            for q in near[n]:
                if q not in seen: seen.add(q); todo.append(q)
        return seen
    def fine(s,pair):
        """Everything the original game lets one reach at some point can be reached by then (perhaps through strange places), and wherever Zoom or Evac may drop one there is a way on"""
        town,cave,boss=s.goal; early=s.safe[:]; early[boss]=True; a=s.reach(pair,(1,0),only=early,stop=town)      # the first errand: nobody has to cross a dangerous land at level 1
        if town not in a or boss not in s.reach(pair,(1,0),only=early,start=town): return False
        back=lambda got: all(s.lands[n] in got for n in got&s.lands.keys())
        for t,need in zip(s.times,s.need):
            got=s.reach(pair,t)
            if not (need<=got and back(got) and back(s.reach(pair,t,s.maybe))): return False
        return True
    def sure(s,pair):
        """the same, for every mix of shortcuts inside places that may or may not be open early"""
        return all(all(s.lands[n] in got for n in got&s.lands.keys()) for t in s.times for m in range(1<<len(s.maybe)) for got in [s.reach(pair,t,[x for i,x in enumerate(s.maybe) if m>>i&1])])
def roll_warps(rng,swaps=4000):
    """Any load zone may lead to any other, always both ways. Start with the world as it is and keep trading two connections at a time, as long as the story can still be finished."""
    w=Routes(); pair=list(w.pair); partner=dict(w.pair); same=lambda a,b: partner.get(a)==b or partner.get(b)==a; k=0; good=pair[:]
    while k<swaps or any(same(*x) for x in pair) and k<swaps*3:
        if k%500==499: good=pair[:] if w.sure(pair) else good; pair=good[:]
        k+=1; i,j=rng.sample(range(len(pair)),2)
        if k>swaps: i=rng.choice([n for n,x in enumerate(pair) if same(*x)]); j=rng.choice([n for n in range(len(pair)) if n!=i])
        (a,b),(c,d)=pair[i],pair[j]
        if rng.random()<.5: c,d=d,c
        if k>swaps*.6 and (same(a,c) or same(b,d)): continue
        old=pair[i],pair[j]; pair[i],pair[j]=(a,c),(b,d)
        if not w.fine(pair): pair[i],pair[j]=old
    if not w.sure(pair): pair=good
    table=[]; log=[]
    for a,b in pair:
        if not same(a,b): table+=[(w.ends[a][1],w.ends[b][2]),(w.ends[b][1],w.ends[a][2])]
        log.append((w.ends[a],w.ends[b]))
    return table,log,w,pair

def victory_text(disc):
    """Four fights hard-code the loser's name ("Evil Jessica is defeated."); let them use the ordinary text, which names whoever was fought."""
    at=[NAMES+4*(n-9001) for n in (9014,9015,9016,9030)]; assert all(struct.unpack('<I',disc.read(o,4))[0] in (0x361690,0x3616a8,0x3616c0) for o in at); return {o-ELF+EXE:0x3616ec for o in at}
CLEARING='map/e01/e01.stb'; CLEARING_SHA='e03d64445df4c8546064f5509f27cab6228fe3365cd84f2c756fa41716a7634f'
INTRO=0x36c40                                 # first step of the opening cutscene in that script
KEEP=((0x36c40,0x36c58),                      # start of a scene
 (0x36cf4,0x36ea4),                           # load Yangus' and Trode's moves, the wagon and Trode
 (0x36f94,0x37018),(0x3712c,0x372e8),         # who plays which part: Hero, Yangus, Trode, wagon
 (0x37a20,0x37b28),(0x37df8,0x37e10),         # shadows; wait until everything is loaded
 (0x37eac,0x37f6c),(0x385b4,0x385e4),(0x38674,0x386b0),(0x38b0c,0x38be4),   # show them, Hero stands, park the wagon
 (0x3c8a4,0x3c94c),                           # the clearing's music
 (0x3c1a8,0x3c268),(0x3c388,0x3c3b8),(0x3c3e8,0x3c484),(0x3c4e4,0x3c6e8),(0x3c6e8,0x3c718),   # camera behind the Hero, everyone in place
 (0x3ca9c,0x3cb50),(0x3cd30,0x3cd78),(0x3cdb4,0x3cdcc))                     # give control back
def skip_intro(disc):
    """Shortens the opening cutscene to the steps that set up the clearing, so a new game starts with the Hero under control."""
    o,z=disc.idx[CLEARING]; d=disc.read(o,z)
    if hashlib.sha256(d).hexdigest()!=CLEARING_SHA: sys.exit('the opening is not what was expected')
    new=b''.join(d[a:b] for a,b in KEEP)
    return [(o+INTRO,new)]
def places(disc):
    o,z=disc.idx['map/map10_1.cfg']
    return {a:b.strip() for a,b in re.findall(r'^M "([^"]+)", *"([^"]*)"',disc.read(o,z).decode('latin1'),re.M)}

def build(disc,seed,opt=None,skip=False):
    opt=dict(PRESETS['peak'],**(opt or {})); on=lambda k:opt[k]!='off'
    for k,v in opt.items():
        if k not in SETTINGS or v not in SETTINGS[k]: sys.exit(f'unknown setting {k}={v}')
    """Returns (patches, spoiler lines)."""
    items=load_items(disc); patches=skip_intro(disc) if skip else []; log=[]; program={}
    R=lambda part:random.Random(f'{seed}:{part}')
    put=lambda name,data:patches.extend((o,data[:z]) for o,z in disc.where(name))
    dat=disc.table('itemdat2.bin'); odat=dat
    par=newpar=disc.table('p_paramlist6.bin'); shelves=None
    base=[(struct.unpack_from('<H',dat,0x40+48*k)[0],struct.unpack_from('<I',dat,0x44+48*k)[0]) for k in range(struct.unpack_from('<I',dat)[0])]; worth=dict(base).__getitem__
    deal=None; skills=None
    if on('skills'): skills=roll_skills(disc.table('skilllist6.bin'),R('skills'),opt['skills'])
    if opt['keys']: items[353]['cat']=7                    # the Stone Sword opens a door of the story: no shop, chest or monster gives it away
    if opt['party']:
        dat,deal,can,wear=deal_party(dat,skills[0] if skills else disc.table('skilllist6.bin'),par,R('party'))
        for k in range(struct.unpack_from('<I',dat)[0]): x=items[struct.unpack_from('<H',dat,0x40+48*k)[0]]; x['who0']=x['who']; x['who']=dat[0x4c+48*k]
        a,_=arm_models(disc,dat); patches+=a
    if on('shops') or opt['prices']:
        old=disc.read(SHOP_BIN+PRICE_FN-OVL,PRICE_LEN)
        if not old.startswith(OLD_FN): sys.exit('shop code is not what was expected')
        tab,dat,g=roll_shops(items,disc.table('shoplist1.bin'),dat,R('shops'),opt['shops'],opt['shops_cursed'],opt['shop_basics'],R('prices') if opt['prices'] else None,R('stalls') if opt['gear']=='none' and on('shops') else None)
        put('shoplist1.bin',tab); patches.append((SHOP_BIN+PRICE_FN-OVL,price_code()))
        shelves=[(k,b,c) for k,_,b,c in g]
        shoplog=['','SHOPS (number, was, now, price)']+[f"{k:3} {items[a]['name']:22} -> {items[b]['name']:24} {c}g" for k,a,b,c in g]
    if on('gear') or opt['party']:
        gear=opt['gear'] if on('gear') else 'fit'; new,g=roll_gear(items,par,R('gear'),gear,opt['gear_cursed'] and gear!='fit',opt['gear_fill'] and gear!='fit'); newpar=new; log+=['','STARTING GEAR']+g
        if opt['gear_resale'] and gear!='none': dat=cap_gear_resale(par,new,dat)
    if on('shops') or opt['prices']: log+=shoplog
    table=disc.table('shoplist1.bin'); shelf=[(k,i,worth(i)*struct.unpack_from('<h',table,0x34+32*k)[0]//100) for k in range(52) for i in struct.unpack_from('<6H',table,0x3c+32*k) if i]
    name=lambda i:items[i]['name']; cursed=opt['shops_cursed']
    if on('prizes'):
        a,b,g=roll_prizes(items,disc.table('casinolist1.bin'),disc.table('medallist1.bin'),worth,R('prizes'),opt['prizes'],cursed); put('casinolist1.bin',a); put('medallist1.bin',b)
        dat=cap_resale(dat,{i:c*TOKEN/2 for w,c,_,i in g if w=='casino'})
        log+=['','CASINO PRIZES (tokens, was, now)']+[f'{c:7} {name(a):22} -> {name(b)}' for w,c,a,b in g if w=='casino']+['','MINI MEDAL REWARDS (medals, was, now)']+[f'{c:7} {name(a):22} -> {name(b)}' for w,c,a,b in g if w=='medals']
    if on('alchemy'):
        pot,g=roll_alchemy(items,disc.table('renkin_recipe5.bin'),worth,R('alchemy'),opt['alchemy'],cursed); put('renkin_recipe5.bin',pot); dat=cap_resale(dat,pot_costs(pot,shelves or shelf))
        log+=['','ALCHEMY (ingredients: was, now)']+[f"{' + '.join(map(name,z)):58} {name(a):22} -> {name(b)}" for a,z,b in g]
    if opt['inns'] or opt['prices']:
        new,g=roll_inns(disc.table('innlist1.bin'),R('inns'),opt['prices']); put('innlist1.bin',new); log+=['','INN PRICES (number, was, now)']+[f'{i:3} {p:4} -> {q}' for i,p,q in g if p]
    magic=None; words=action_names(disc) if on('skills') or on('spells') else {}; word=lambda a:words.get(a,'?')
    if on('spells'):
        magic,newpar,g=roll_spells(disc.table('magiclist3.bin'),newpar,disc.table('skilllist6.bin'),R('spells'),opt['spells']); put('magiclist3.bin',magic); log+=['','SPELLS (hero, level, was, now)']+[f'{WHO[c][0]:8} {L:3}  {word(a):16} -> {word(b)}' for c,L,a,b in g]
    owner=lambda t:WHO[next((c for c,d in enumerate(deal or ()) if t in d),TREES[t][0])][0]
    if deal:
        learn,newpar,a,code=teach_party(deal,skills[0] if skills else disc.table('skilllist6.bin'),newpar,magic or disc.table('magiclist3.bin'),par); put('skilllist6.bin',learn); program.update({x:0x10000000|struct.unpack('<I',disc.read(ELF+x-EXE,4))[0]&0xffff for x in code})
        for at,v in a.items():
            for q in range(0,len(v),4): program[at+q]=struct.unpack_from('<I',v,q)[0]
        log+=['','THE PARTY (weapons each hero can use and gets the skills for)']+[f"{WHO[c][0]:8} "+', '.join(TREES[t][1] for t in d) for c,d in enumerate(deal)]
        log+=['','WHO CAN WEAR IT']+[f"{items[i]['name']:26} {', '.join(n for n,b in WHO if w&b)}" for i,_,w in wear]
    if skills:
        new,g=skills; deal or put('skilllist6.bin',new); log+=['','SKILLS (hero, tree, points, was, now)']+[f'{owner(t):8} {TREES[t][1]:11} {p:3}  {word(a):24} -> {word(b)}' for t,p,a,b in g]
    if deal: patches+=label_party(disc,deal)
    if deal or skills: patches+=say_skills(disc,learn if deal else skills[0],action_names(disc),deal)
    if opt['growth']: newpar,g=roll_growth(newpar,R('growth')); log+=['','GROWTH (what each hero gains per level is what this hero used to gain)']+[f"{n:13} "+', '.join(f'{WHO[c][0]}: {WHO[f][0]}' for c,f in enumerate(to)) for n,to in g]
    if on('folk'):
        a,g=roll_folk(disc,R('folk'),opt['folk']); patches+=a; pl=places(disc); log+=['','TOWNSFOLK (place, was, now)']+[f"{(pl.get(p) or p)+' ('+p+')':44} {a[6:-4]:10} -> {b[6:-4]}" for p,a,b in g]
    moved={}
    if on('doors'):
        a,moved,g=roll_doors(disc,R('doors'),opt['doors']); patches+=a; program.update(door_code()); pl=places(disc); say2=lambda r:(pl.get(r) or r).replace('<endash>','-'); log+=['','DOORS (the door that led to, now leads to)']+[f'{say2(r):40} -> {say2(q)}' for m,r,q in g]
    if opt['zones']:
        number_maps(disc); table,g,_,_=roll_warps(R('zones')); program.update(warp_code(table)); pl=places(disc)
        name=lambda r:(pl.get(r) or r).replace('<endash>','-'); end=lambda e:('World map, at ' if e[3][1]=='outside' else '')+f'{name(e[3][0])} ({e[3][0]})'+('' if e[3][1] in ('outside','inside') else ', '+re.sub(r'\S+$',lambda m:name(m[0]),e[3][1]))
        log+=['','LOAD ZONES (every way works in both directions)']+sorted(f'{end(a):70} <-> {end(b)}' for a,b in g)
    if opt['music']: a,g=roll_music(disc,R('music')); patches+=a; log+=['','MUSIC (was, now)']+[f'{x:55} -> {y}' for x,y in g]
    if on('sizes'): a,g=roll_sizes(disc,R('sizes'),opt['sizes']); patches+=a; log+=['','SIZES (model, times its normal size)']+[f'{n:28} x{f:.2f}' for n,f in g]
    if on('colours'): a,g=roll_colours(disc,R('colours'),opt['colours']); patches+=a; log+=['','COLOURS (model, turned round the colour circle by)']+[f'{n:28} {f:.0f} degrees' for n,f in g]
    if newpar!=par: put('p_paramlist6.bin',newpar)
    if dat!=odat: put('itemdat2.bin',dat)
    mon=omon=disc.table('btl_monster_param_10.bin'); mname=lambda i,at={}: at.setdefault(i,next(omon[o:o+32].split(b'\0')[0].decode('latin1') for o in range(80,80+128*603,128) if struct.unpack_from('<H',omon,o+122)[0]==i))
    lives={}; tile=disc.table('tiledata_10.bin'); otile=tile
    if on('monsters'):
        mon,tile,hab,lives,g=roll_monsters(disc,mon,R('monsters'),not on('bosses'),opt['monsters'],opt['strength'],opt['metals'],opt['mimics']); put('habitat_2.bin',hab)
        log+=['','MONSTERS (area level, was, now)']+[f'{L:3} {mname(x):22} -> {mname(y)}'+(f'  ({n} moves adjusted)' if n else '') for L,x,y,n in g]
    if on('drops'):
        mon,g=roll_drops(disc,items,mon,R('drops'),opt['drops'],worth); log+=['','MONSTER DROPS (monster, was, now)']+[f"{mname(i):22} {items[a]['name']:22} -> {items[b]['name']}" for i,a,b in g]
    bossswaps=None
    if on('bosses'):
        mon,tile,act,spot,g=roll_bosses(disc,mon,tile,lives,R('bosses'),opt['bosses'],opt['boss_strength'],R('twins') if opt['twins'] else None); put('btl_action_def_18.bin',act); put('btl_eventinfo.bin',spot); program.update(victory_text(disc))
        bossswaps=[(L,a,b) for L,_,a,b,_ in g]; many=lambda v:' + '.join(mname(i) for i in v)
        log+=['','BOSSES (strength, place in the story belongs to, now fought there)']+[f'{L:3} {many(a):22} -> {many(b)}'+(f'  ({n} moves adjusted)' if n else '') for L,_,a,b,n in g]
    if opt['arena']:
        mon,tile,g=roll_arena(disc,mon,tile,R('arena')); log+=['','MONSTER ARENA (rival teams from the first fight to the last: was, now)']+[f"{' + '.join(map(mname,a)):60} -> {' + '.join(map(mname,b))}" for a,b in g]
    if opt['tricks']:
        words=dict(words or action_names(disc)); words.update({ATTACK:'attack',153:'mighty blow',262:'Psyche Up'}); mon,g=roll_tricks(disc,mon,tile,R('tricks')); log+=['','MONSTER MOVES (area level, monster, was, now)']+[f"{L:3} {mname(i):22} "+', '.join(f'{word(a)} -> {word(b)}' for a,b in v) for L,i,v in g]
    scaled=not on('monsters') or opt['strength']!='original'; cast=mon
    loot=None
    if on('loot'): loot,lootlog=roll_loot(disc.table('treasurelist4.cfg'),R('loot'),opt['loot'],items,worth)
    if opt['keys']:
        cfg=disc.table('treasurelist4.cfg'); lootlog=lootlog if loot else [(m[2].decode(),int(m[5].split(b',')[-1]),(int(m[3]),int(m[4])),None) for m in ROW.finditer(cfg)]
        loot,a,keylog=roll_keys(disc,loot or cfg,items,R('keys'),moved); patches+=a; now={m[2].decode():(int(m[3]),int(m[4])) for m in ROW.finditer(loot)}; lootlog=[(n,l,x,now[n]) for n,l,x,_ in lootlog if on('loot') or now[n]!=x]
    if on('loot'):
        loot=spread_empty(loot,R('empty')); orig={m[2].decode():m for m in ROW.finditer(disc.table('treasurelist4.cfg'))}; now={m[2].decode():(int(m[3]),int(m[4])) for m in ROW.finditer(loot)}; known={n:(l,x) for n,l,x,_ in lootlog}; full=lambda n:now[n][1]>0
        lootlog=[(n,*known.get(n,(int(m[5].split(b',')[-1]),(int(orig[n][3]),int(orig[n][4])))),now[n]) for m in ROW.finditer(loot) for n in [m[2].decode()] if n in known or full(n) and int(m[3])>=0 and now[n]!=(int(orig[n][3]),int(orig[n][4]))]
    if opt['difficulty'] and scaled or on('infamous') or opt['danger']:
        ans=None; _,t0,at,slots,sets,wild,_=monster_data(disc)
        if opt['difficulty'] and scaled:
            j=Journey(disc,items); cfg=disc.table('treasurelist4.cfg'); was=j.world(par,shelf,cfg); now=j.world(newpar,shelves or shelf,loot or cfg,magic,moved)
            mon,ans=answer(j,disc,omon,mon,otile,tile,was,now,lives,bossswaps,opt,R('answer'))
            log+=['',f"MONSTERS ANSWER TO YOUR GEAR (difficulty {opt['difficulty']} of 10; area level, what this seed's gear does to your damage and defence)"]+[f'{L:3}  x{ans[L][0]:.2f}  {2*ans[L][1]:+.0f}' for L in (1,3,5,8,11,14,17,20,25,30,40)]
        if opt['danger'] and opt['monsters']=='random' and scaled:
            mon,tile,g=roll_danger(disc,omon,mon,tile,lives,R('danger'))
            log+=['','DANGER MONSTERS (area level, monster, its own level, number of encounter areas)']+[f'{L:3} {mname(y):22} level {o}, in {n}' for L,y,o,n in g]
        if on('infamous'):
            mon,spots,stats,g=roll_infamous(disc,mon,R('infamous'),opt['infamous']=='fitted',ans); o,z=disc.idx['bin_ext/mos_place_4.bin']; patches.append((o,spots)); put('btl_monster_team_ex_5.bin',stats)
            log+=['','INFAMOUS MONSTERS (place belongs to, now waiting there)']+[f"{mname(x):22} -> {mname(y)}"+{1:'  (by day)',2:'  (by night)'}.get(w,'')+('  (after the story)' if s==7 else '') for s,x,y,w in g]
    if on('finale'):
        at=monster_data(disc)[2]; j=Journey(disc,items); cfg=disc.table('treasurelist4.cfg'); was=j.world(par,shelf,cfg); now=j.world(newpar,shelves or shelf,loot or cfg,magic,moved) if opt['difficulty'] and scaled else was
        fair=lambda q,at,x,y,L,turns: even_out(j,omon,q,at,was,now,x,y,L,threat_of(opt['difficulty'])**.6 if opt['difficulty'] and scaled else 1,True,turns)
        m2,tile,body,g=roll_finale(disc,omon,cast,tile,R('finale'),opt['finale'],fair,lambda b,i,L,new: hardest(j,b,at,[i],now if new else was,L)); a={r for _,r,_,_ in FINALE}; q=bytearray(mon)
        for o in range(80,80+128*603,128):
            if struct.unpack_from('<H',omon,o+122)[0] in a: q[o:o+128]=m2[o:o+128]
        mon=bytes(q); put('btl_monster_id_6.bin',body); log+=['','THE FINALE (they still call themselves Rhapthorne)']+[f'{L:3} {w} final fight: {mname(v)}' for (L,x,v),w in zip(g,('first','second'))]
    if opt['rewards']: mon,g=roll_rewards(mon,R('rewards')); log+=['','REWARDS (monster: experience was, now; gold was, now)']+[f'{mname(i):22} {v[0]:6} -> {w[0]:6}   {v[1]:6} -> {w[1]:6}' for i,v,w in g]
    if tile!=otile: put('tiledata_10.bin',tile)
    if mon!=omon: put('btl_monster_param_10.bin',mon)
    if loot:
        new,g=loot,lootlog; pl=places(disc)
        for o,z in disc.where('treasurelist4.cfg'): patches.append((o,new[:z]))
        say=lambda p:'(empty)' if p[0]<=0 and p[1]<=0 else items[p[1]]['name'] if p[0]==0 else f'{p[1]} gold' if p[0]==1 else f'Dungeon map #{p[1]}' if p[0]==2 else f'MIMIC (type {p[1]})'
        def where(n):
            a=n.split('-')[0]; return 'World map' if a=='f01' else pl.get(a) or a
        lk={1:" [Thief's Key]",2:' [Magic Key]'}
        if opt['keys']:
            spot=lambda n:(f'{where(n)} ({n})' if '-' in n else f"{pl.get(n.split('/')[-1][:-4]) or n} (handed over there)").replace('<endash>','-')
            log+=['','KEY ITEMS (where the story used to have it, where it is now)']+[f"{items[k]['name']:22} {spot(a):46} -> {'the same place' if a==b else spot(b)}" for k,a,b in keylog if k in KEYS]
        log+=['','WORLD LOOT']+[f'{where(n)+" ("+n+")"+lk.get(l,""):62} {say(a):22} -> {say(b)}' for n,l,a,b in g]
    if program: a,fix=patch_program(disc,program); w,=struct.unpack('<I',disc.read(SPARE,4)); patches+=a+[(SPARE,struct.pack('<I',w^fix))]
    return patches,log

def game_name(seed,opt,skip=False): return f'Dragon Quest VIII - {TITLES[preset_of(opt)]} {seed}'+' (no intro)'*skip
def describe(seed,opt):
    """One line that is enough to make the same game again."""
    name=preset_of(opt)
    if name!='custom': return f'Seed {seed}, {TITLES[name]} (--seed {seed} --preset {name})'
    return f'Seed {seed}, Custom (--seed {seed} --set '+' '.join(f'{k}={str(v).lower()}' for k,v in opt.items())+')'
TABLES=('itemdat2.bin','shoplist1.bin','p_paramlist6.bin','btl_monster_param_10.bin','tiledata_10.bin','habitat_2.bin','btl_action_def_18.bin','btl_eventinfo.bin','treasurelist4.cfg','mos_place_4.bin','btl_monster_team_ex_5.bin','casinolist1.bin','medallist1.bin','renkin_recipe5.bin','innlist1.bin','skilllist6.bin','magiclist3.bin','action_name_1.txt','skill_info_1.txt')
def fingerprint(disc):
    """Covers the program file and every table the randomizer reads or changes."""
    h=hashlib.sha256(disc.read(ELF,2960032)+disc.read(*INDEX)+disc.read(SHOP_BIN+PRICE_FN-OVL,PRICE_LEN))
    for n in TABLES:
        for o,z in disc.where(n): h.update(disc.read(o,z))
    h.update(disc.read(*disc.idx[CLEARING])+disc.read(*INDEX2)+disc.read(*disc.idx['dbg/dbgsnd_1.txt']))
    for n in sorted(n for n in disc.idx if n.startswith(FOLK) or n.startswith('map/') and n.endswith('.map')): h.update(disc.read(*disc.idx[n]))
    return h.hexdigest()
def open_game(path):
    """Opens the player's ISO for reading, or stops with a message that says what is wrong with it."""
    if not os.path.isfile(path): sys.exit('That file was not found. Is the drive it is on connected?')
    size=os.path.getsize(path)
    with open(path,'rb') as f: head=f.read(16); f.seek(0x8000); cd=f.read(6)
    if head[:8]==b'MComprHD' or head[:4] in (b'CISO',b'ZISO') or head[:2] in (b'\x1f\x8b',b'PK',b'7z'): sys.exit('That file is compressed. Please convert or extract it to a plain .iso first.')
    if cd!=b'\x01CD001': sys.exit('That file is not a plain PS2 .iso.')
    if size!=SIZE: sys.exit('That is not a full US copy of Dragon Quest VIII (SLUS-21207): the size is different. Other regions and incomplete copies do not work.')
    try: disc=Disc(path); good=fingerprint(disc)==CLEAN
    except Exception: good=False
    if not good: sys.exit('That copy of the game has been changed, for example by a randomizer. Please choose your original, unmodified .iso.')
    return disc
def is_ours(path,source=''):
    """True only for a game this program made: it has the name we give, and it holds a changed copy of the game.
    An untouched disc, the chosen original, links, renamed games and every other file are never ours."""
    if not re.fullmatch(r'Dragon Quest VIII - (%s) \d{1,18}( \(no intro\))?( \(\d+\))?\.iso'%'|'.join(map(re.escape,TITLES.values())),os.path.basename(path)): return False
    try:
        if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path)!=SIZE: return False
        if source and os.path.exists(source) and os.path.samefile(path,source): return False
        d=Disc(path)
        try: return fingerprint(d)!=CLEAN
        finally: d.f.close()
    except Exception: return False              # when in doubt, leave it alone
def made_games(folders,source=''):
    """The randomized games directly inside these folders."""
    out={}
    for d in folders:
        try: names=sorted(os.listdir(d))
        except OSError: continue
        for n in names:
            p=os.path.join(d,n)
            if is_ours(p,source): out.setdefault(os.path.realpath(p),p)
    return list(out.values())
def delete_games(paths,source=''):
    """Deletes them, checking each one again first. Returns (deleted, could not delete)."""
    done,bad=[],[]
    for p in paths:
        try:
            if not is_ours(p,source): raise OSError
            os.remove(p); done.append(p)
        except OSError: bad.append(p)
    return done,bad
def create(source,seed,opt,out=None,progress=None,spoilers=None,skip=False):
    """Makes one randomized copy and its spoiler list; returns both paths."""
    disc=open_game(source); patches,log=build(disc,seed,opt,skip)
    out=out or os.path.join(ROMS,game_name(seed,opt,skip)+'.iso'); write_iso(source,out,patches,progress)
    spoilers=spoilers or os.path.join(HERE,'spoilers'); os.makedirs(spoilers,exist_ok=True); sp=os.path.join(spoilers,os.path.basename(out)[:-4]+'.txt')
    with open(sp,'w',encoding='utf-8') as f: f.write('\n'.join([describe(seed,opt)]+['Opening cutscene skipped (--skip-intro)']*skip+log)+'\n')
    return out,sp
def main():
    a=argparse.ArgumentParser(); a.add_argument('--seed',type=int); a.add_argument('--preset',choices=list(PRESETS),default='peak')
    a.add_argument('--set',nargs='*',default=[],metavar='NAME=VALUE',help='; '.join(f"{k}: {', '.join(str(x).lower() for x in v)}" for k,v in SETTINGS.items()))
    a.add_argument('--skip-intro',action='store_true',help='start a new game in the clearing, without the long opening cutscene; does not change what the seed gives')
    a.add_argument('--source',default=SRC); a.add_argument('--out'); a.add_argument('--dry-run',action='store_true',help='only show the spoiler list'); o=a.parse_args()
    opt=dict(PRESETS[o.preset])
    for x in o.set:
        k,_,v=x.partition('='); ok={str(c).lower():c for c in SETTINGS.get(k,())}
        if v not in ok: sys.exit(f'unknown setting {x}')
        opt[k]=ok[v]
    seed=o.seed if o.seed is not None else random.SystemRandom().randrange(10**9)
    if o.dry_run: print(describe(seed,opt),*build(open_game(o.source),seed,opt)[1],sep='\n'); return
    out,sp=create(o.source,seed,opt,o.out,skip=o.skip_intro); print(describe(seed,opt)); print('Wrote',out); print('Spoilers:',sp)
if __name__=='__main__': main()
