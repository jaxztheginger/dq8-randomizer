"""Reader/extractor for Level-5 HD6 indexes (Dragon Quest VIII PS2).
Entry (8 bytes LE): name offset 18 bits | start sector 22 bits | size/16 24 bits.
Name: 0-based (word 0 is empty) dictionary tokens, 7 bits per byte little-endian (high bit = continue), 0 ends."""
import struct,sys,os,re
class HD6:
    def __init__(s,base):
        d=base if isinstance(base,bytes) else open(base+'.HD6','rb').read(); base='' if isinstance(base,bytes) else base; h=struct.unpack('<13I',d[:52]); assert h[0]==0x364448
        words=[w.decode('latin1') for w in d[h[1]:h[5]].split(b'\0')]
        st=d[h[5]:h[5]+h[6]]; s.dat=base+'.DAT'; s.files=[]
        for i in range(h[9]):
            v=struct.unpack_from('<Q',d,h[10]+8*i)[0]; p=v&0x3ffff; name=''
            while p<len(st) and st[p]:
                t=st[p]
                if t&0x80:
                    if p+1>=len(st): break
                    p+=1; t=(t&0x7f)|st[p]<<7
                name+=words[t]; p+=1
            s.files.append((name.replace('\\','/'),(v>>18)&0x3fffff,(v>>40)*16))
        s.words=words; s.count=h[3]
    def read(s,f):
        with open(s.dat,'rb') as h: h.seek(f[1]*2048); return h.read(f[2])
if __name__=='__main__':
    a=HD6(sys.argv[1])
    if len(sys.argv)<3:
        for n,o,z in a.files: print(f'{o:7} {z:10} {n}')
    else:
        r=re.compile(sys.argv[2])
        for f in a.files:
            if not f[0]: continue
            if r.search(f[0]):
                p=os.path.join(sys.argv[3],f[0]); assert '..' not in p.split('/')
                os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(a.read(f))
