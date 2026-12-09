"""TIM2/TIM3 디코드·인코드 (단일 픽처 위주)"""
import struct
from PIL import Image
def hdr(b,o=0x10):
    tot,cs,isz,hs,cc,pf,mm,ct,it,w,h=struct.unpack_from('<IIIHHBBBBHH',b,o)
    return dict(tot=tot,cs=cs,isz=isz,hs=hs,cc=cc,ct=ct,it=it,w=w,h=h,o=o)
def pics(b):
    n=struct.unpack_from('<H',b,6)[0]; o=0x10; out=[]
    for i in range(n):
        h=hdr(b,o); out.append(h); o+=h['tot']
    return out
def _clut(b,h):
    co=h['o']+h['hs']+h['isz']; n=h['cc']; ct=h['ct']&0x3f
    cols=[]
    for i in range(n):
        if ct==3: r,g,bb,a=b[co+4*i:co+4*i+4]
        elif ct==2: r,g,bb=b[co+3*i:co+3*i+3]; a=0x80
        else:
            v=struct.unpack_from('<H',b,co+2*i)[0]; r=(v&31)<<3; g=((v>>5)&31)<<3; bb=((v>>10)&31)<<3; a=0x80 if v&0x8000 else 0
        cols.append((r,g,bb,min(255,a*2)))
    if h['it']==5 and not (h['ct']&0x80):
        cols=swz(cols)
    return cols
def swz(c):
    c=list(c)
    for blk in range(0,len(c),32):
        c[blk+8:blk+16],c[blk+16:blk+24]=c[blk+16:blk+24],c[blk+8:blk+16]
    return c
def decode(b,h=None,pal=None):
    h=h or pics(b)[0]; w,ht=h['w'],h['h']; io=h['o']+h['hs']
    img=Image.new('RGBA',(w,ht)); px=[]
    if h['it'] in (4,5):
        cols=pal or _clut(b,h)
        if h['it']==5: idx=b[io:io+w*ht]
        else:
            idx=bytearray()
            for x in b[io:io+(w*ht+1)//2]: idx+=bytes((x&15,x>>4))
        px=[cols[i] if i<len(cols) else (0,0,0,0) for i in idx[:w*ht]]
    elif h['it']==3:
        px=[(b[io+4*i],b[io+4*i+1],b[io+4*i+2],min(255,b[io+4*i+3]*2)) for i in range(w*ht)]
    elif h['it']==2:
        px=[(b[io+3*i],b[io+3*i+1],b[io+3*i+2],255) for i in range(w*ht)]
    elif h['it']==1:
        for i in range(w*ht):
            v=struct.unpack_from('<H',b,io+2*i)[0]; px.append(((v&31)<<3,((v>>5)&31)<<3,((v>>10)&31)<<3,255 if v&0x8000 else 0))
    img.putdata(px); return img
