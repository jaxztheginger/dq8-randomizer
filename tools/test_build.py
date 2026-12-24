"""test_build.py N [first seed]: build N seeds with every preset, plus one with random settings; nothing may crash, no two patches may overlap, and the program's checksum must stay the same."""
import sys; sys.path.insert(0,'.'); from dq8rando import *
N,S0=int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0; d=Disc(SRC)
xor=lambda b: __import__('functools').reduce(lambda a,x:a^x,struct.unpack(f'<{len(b)//4}I',b),0)
for s in range(S0,S0+N):
    r=random.Random(s); some={k:r.choice(v) for k,v in SETTINGS.items()}
    for name,opt in [(p,dict(PRESETS[p])) for p in PRESETS]+[('mix',some)]:
        try: pa,log=build(d,str(s),opt,skip=bool(s%2))
        except BaseException as e: sys.exit(f'seed {s} {name}: {e!r}\n{opt}')
        iv=sorted((o,o+len(b)) for o,b in pa); assert all(a[1]<=b[0] for a,b in zip(iv,iv[1:])),(s,name,'overlap')
        assert not xor(b''.join(b for o,b in pa if ELF<=o<ELF+2960032))^xor(b''.join(d.read(o,len(b)) for o,b in pa if ELF<=o<ELF+2960032)),(s,name,'checksum')
print(N,'seeds build from',S0)
