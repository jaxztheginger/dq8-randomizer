"""Checks many seeds, and runs the patched price code in a tiny MIPS interpreter."""
import sys,struct,collections,random; sys.path.insert(0,'.'); from dq8rando import *
d=Disc(SRC,'disc/DATA'); it=load_items(d); T=d.table('shoplist1.bin'); D=d.table('itemdat2.bin'); L=d.table('treasurelist4.cfg')
cost={struct.unpack_from('<H',D,0x40+48*k)[0]:struct.unpack_from('<I',D,0x44+48*k)[0] for k in range(359)}
W=struct.unpack('<20I',price_code())
def sim(rec,item):
    r=[0]*32; r[4]=item; r[31]=-1; pc=0; nxt=1; sx=lambda v:v-65536 if v&0x8000 else v; n=0
    while pc!=-1:
        if pc==(0x24c4c0): return 'normal'
        w=W[pc]; op,rs,rt,rd,im=w>>26,w>>21&31,w>>16&31,w>>11&31,sx(w&65535); a=nxt; b=nxt+1 if nxt not in(-1,0x24c4c0) else nxt; n+=1; assert n<200
        if op==15: r[rt]=im<<16
        elif op==35: r[rt]=0 if r[rs]+im==0x415b64 else 1/0
        elif op==9: r[rt]=r[rs]+im
        elif op==10: r[rt]=int(r[rs]<im)
        elif op==33: r[rt]=struct.unpack_from('<h',rec,r[rs]+im)[0]
        elif op==37: r[rt]=struct.unpack_from('<H',rec,r[rs]+im)[0]
        elif op==4: b=pc+1+im if r[rs]==r[rt] else b
        elif op==5: b=pc+1+im if r[rs]!=r[rt] else b
        elif op==20:
            if r[rs]==r[rt]: b=pc+1+im
            else: a=pc+2; b=pc+3
        elif op==2: b=0x24c4c0
        elif op==0 and w&63==0x21: r[rd]=r[rs]+r[rt]
        elif op==0 and w&63==8: b=r[rs]
        elif w: raise Exception(hex(w))
        pc,nxt=a,b
    return r[2]
seen=collections.Counter(); N=int(sys.argv[1]) if len(sys.argv)>1 else 150; NAME=sys.argv[2] if len(sys.argv)>2 else 'peak'; OPT=PRESETS[NAME]; S0=int(sys.argv[3]) if len(sys.argv)>3 else 0; CH=NAME=='chaos'; worth=cost.__getitem__
for s in range(S0,S0+N):
    R=lambda p:random.Random(f'{s}:{p}')
    t,dat,log=roll_shops(it,T,D,R('shops'),OPT['shops'],OPT['shops_cursed'])
    for k in range(52):
        o=T[0x30+32*k:0x50+32*k]; n=t[0x30+32*k:0x50+32*k]; a=[x for x in struct.unpack_from('<6H',o,12) if x]; b=[x for x in struct.unpack_from('<6H',n,12) if x]
        assert len(a)==len(b)==len(set(b)) and n[24:26]==b'\0\0' and o[:6]==n[:6]
        for x,y in zip(a,b):
            p=cost[x]*struct.unpack_from('<h',o,4)[0]//100; assert sim(n,y)==p,(k,x,y,p,sim(n,y)); seen[y]+=1
            q=next(i for i in range(359) if struct.unpack_from('<H',dat,0x40+48*i)[0]==y); assert struct.unpack_from('<I',dat,0x40+48*q+0x2c)[0]*2<=p; assert CH or (it[x]['cat']<=5)==(it[y]['cat']<=5); assert OPT['shops_cursed'] or it[y]['name'] not in CURSED; assert y==x or y not in NOT_SOLD
    assert len(dat)==len(D) and sim(t[0x30:0x50],999)=='normal'
    n,g=roll_loot(L,R('loot'),OPT['loot'],it,worth); assert len(n)==len(L)
    A,B=list(ROW.finditer(L)),list(ROW.finditer(n)); assert len(A)==len(B)==969 and all(x[1]==y[1] and x[5]==y[5] for x,y in zip(A,B))
    cnt=lambda Z,f:collections.Counter((x[3],x[4]) for x in Z if f(x)); same=lambda x:x[3]!=b'0' or int(x[4]) in FIXED|{MEDAL,IRON_NAIL,-1}
    assert cnt(A,(lambda x:True) if not CH else same)==cnt(B,(lambda x:True) if not CH else same)
    if CH: assert all(int(x[4]) in it and it[int(x[4])]['name'].strip() and (int(x[4]) not in NOT_SOLD or int(x[4])==MEDAL) for x in B if x[3]==b'0' and int(x[4])>0 and int(x[4]) not in FIXED)
    for x,y in zip(A,B):
        nm=x[2].decode(); assert (x[4]==b'-1')==(y[4]==b'-1')
        if y[3]==b'2': assert '-tbox-' in nm
        if y[3]==b'3': assert '-tbox-' in nm or nm.startswith('f01')
        if int(x[3])==0 and int(x[4]) in FIXED: assert (x[3],x[4])==(y[3],y[4])
        if (y[3],y[4])==(b'0',b'303'): assert y[5].endswith(b',0')
print(NAME,N,'seeds pass; distinct shop items',len(seen),'loot spots moved',len(g))
