"""Draws the program icon: a gold die on a dark blue tile."""
import os; from PIL import Image, ImageDraw
H=os.path.dirname(os.path.abspath(__file__)); n=1024; im=Image.new('RGBA',(n,n)); d=ImageDraw.Draw(im)
d.rounded_rectangle((32,32,992,992),200,fill='#1a2747',outline='#f2f4fb',width=36)
T=(512,190); A=(230,345); B=(794,345); M=(512,500); L=(230,670); R=(794,670); S=(512,835)
d.polygon([T,B,M,A],fill='#ffe08a'); d.polygon([A,M,S,L],fill='#f5c542'); d.polygon([M,B,R,S],fill='#d19c1f')
def pip(o,u,v,a,b,r=30):
    c=[o[i]+(u[i]-o[i])*a+(v[i]-o[i])*b for i in (0,1)]; e=[((u[i]-o[i])*.085,(v[i]-o[i])*.085) for i in (0,1)]
    import math; d.polygon([(c[0]+math.cos(t/20*math.pi)*e[0][0]+math.sin(t/20*math.pi)*e[0][1],c[1]+math.cos(t/20*math.pi)*e[1][0]+math.sin(t/20*math.pi)*e[1][1]) for t in range(40)],fill='#1a2747')
pip(T,B,A,.5,.5)
for a,b in ((.25,.25),(.5,.5),(.75,.75)): pip(A,M,L,a,b)
for a in (.27,.73):
    for b in (.27,.73): pip(M,B,S,a,b)
side=Image.new('RGB',(328,628),'#101a33'); q=im.resize((250,250),Image.LANCZOS); side.paste(q,(39,150),q); side.save(H+'/side.bmp'); im.resize((256,256),Image.LANCZOS).save(H+'/icon.png'); im.resize((256,256),Image.LANCZOS).save(H+'/icon.ico',sizes=[(x,x) for x in (16,24,32,48,64,128,256)])
