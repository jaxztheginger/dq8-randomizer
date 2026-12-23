"""verify_iso.py ISO SEED [PRESET] [skip]: every changed byte lies inside an intended patch, and every patch is in place."""
import sys; sys.path[:0]=['.','pylib']; import numpy as np; from dq8rando import *
P,_=build(Disc(SRC,'disc/DATA'),int(sys.argv[2]),PRESETS[sys.argv[3] if len(sys.argv)>3 else 'peak'],'skip' in sys.argv[4:]); ok=[(o,o+len(b)) for o,b in P]; f=open(SRC,'rb'); g=open(sys.argv[1],'rb'); pos=out=n=0; S=1<<24
while a:=f.read(S):
    b=g.read(S)
    if a!=b:
        x=np.nonzero(np.frombuffer(a,'u1')!=np.frombuffer(b,'u1'))[0]+pos; m=np.zeros(len(x),bool); n+=len(x)
        for s,e in ok: m|=(x>=s)&(x<e)
        out+=int((~m).sum())
    pos+=S
print('changed bytes',n,'| outside intended tables',out,'| patches in place',all((g.seek(o),g.read(len(b))==b)[1] for o,b in P))
