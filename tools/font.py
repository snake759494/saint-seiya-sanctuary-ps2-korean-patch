"""font.bin + ELF 코드표 재구성.
큰 글꼴표(ELF 0x306244, 1487쌍)에서 한자·가나 항목을 한글로 교체."""
import struct,os,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
TAB=0x306244; NBIG=1487
TTF='NanumSquareNeo-cBd.ttf'
def load_font(raw):
    n=struct.unpack_from('<I',raw,4)[0]; offs=list(struct.unpack_from(f'<{n}I',raw,8))
    ends=offs[1:]+[len(raw)]
    return [raw[o:e] for o,e in zip(offs,ends)], raw[8+4*n:offs[0]]
def glyph_tim(pix,w,h=24):
    """pix: 0..15 리스트 → TIM2 (원본과 같은 헤더)"""
    isz=(w*h+1)//2; isz=(isz+15)//16*16
    tot=0x30+isz
    b=bytearray(b'TIM2'+bytes([4,0,1,0])+bytes(8))
    b+=struct.pack('<IIIHHBBBBHH',tot,0,isz,0x30,0,0,1,0,4,w,h)
    # GsTex0 등은 원본 값 형식 따라 계산: 원본 첫 글리프 참고해 채움
    b+=bytes(0x30-0x18)
    data=bytearray(isz)
    for i in range(0,w*h,2):
        lo=pix[i]; hi=pix[i+1] if i+1<w*h else 0
        data[i//2]=lo|(hi<<4)
    return bytes(b)+bytes(data)
def render(ch,font,w=20,h=24,size=19,dy=0):
    S=4
    im=Image.new('L',(w*S,h*S),0); d=ImageDraw.Draw(im)
    fnt=font
    bb=d.textbbox((0,0),ch,font=fnt)
    x=(w*S-(bb[2]-bb[0]))//2-bb[0]; y=(h*S-(bb[3]-bb[1]))//2-bb[1]+dy*S
    d.text((x,y),ch,font=fnt,fill=255)
    a=im.resize((w,h),Image.LANCZOS)
    body=[v/255 for v in a.getdata()]
    # 테두리: 본체(>0.25) 팽창 1px(8방향)
    m=[1 if v>0.2 else 0 for v in body]
    out=[]
    for y in range(h):
        for x in range(w):
            i=y*w+x; v=body[i]
            if v>0.2: out.append(min(15,4+round(11*min(1,(v-0.2)/0.6)))); continue
            near=any(m[(yy)*w+xx] for yy in range(max(0,y-1),min(h,y+2)) for xx in range(max(0,x-1),min(w,x+2)))
            out.append(4 if near else 0)
    return out
FONT_TTF='NanumSquareNeo-dEb.ttf'; FONT_SZ=19
def removable(c):
    return 0x3041<=c<=0x30fa or 0x3400<=c<=0x9fff or c in (0x3005,0x3013)
def build(raw,elf,hangul):
    gl,hdr=load_font(raw)
    tab=[struct.unpack_from('<HH',elf,TAB+4*i) for i in range(NBIG)]
    # 20폭 원본 글리프의 헤더(GsTex 등) 견본
    tmpl=None
    for g in gl:
        if struct.unpack_from('<H',g,0x24)[0]==20 and struct.unpack_from('<H',g,0x26)[0]==24: tmpl=g[:0x40]; break
    kanji=[(c,k) for c,k in tab if 0x3400<=c<=0x9fff or c in (0x3005,0x3013)]
    kana=[(c,k) for c,k in tab if 0x3041<=c<=0x30fa]
    keep=[(c,k) for c,k in tab if not removable(c)]
    wid=lambda k: struct.unpack_from('<H',gl[k],0x24)[0]
    free=[x for x in kanji+kana[::-1] if wid(x[1])>=20]   # 20폭 이상 슬롯만(작은 슬롯에 넣으면 부팅 멈춤)
    free+= [x for x in kanji+kana[::-1] if wid(x[1])<20]
    assert len(hangul)<=len(free),('한글 글자 수 초과',len(hangul),len(free))
    used=free[:len(hangul)]; rest=free[len(hangul):]
    f=ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),FONT_TTF),FONT_SZ*4)
    new=list(tab)
    newtab=keep+rest
    for ch,(c,k) in zip(hangul,used):
        pix=render(ch,f); g=bytearray(tmpl)+bytearray(glyph_tim(pix,20)[0x40:])
        g+=bytes(max(0,len(gl[k])-len(g))); gl[k]=bytes(g); newtab.append((ord(ch),k))
    newtab.sort()
    for i,(c,k) in enumerate(newtab): struct.pack_into('<HH',elf,TAB+4*i,c,k)
    # font.bin 재조립 (FJF, 0x10 정렬)
    n=len(gl); out=bytearray(raw[:8+4*n]+hdr); offs=[]
    for g in gl:
        while len(out)%16: out.append(0)
        offs.append(len(out)); out+=g
    struct.pack_into(f'<{n}I',out,8,*offs)
    return bytes(out)
