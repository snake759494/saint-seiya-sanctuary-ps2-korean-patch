"""로고 장면에 작은 한글 자막을 덧입힌다(원본 로고는 가리지 않음). work/t/NAME.SFD → work/mv/ko/NAME.SFD"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.path.insert(0,os.path.dirname(__file__))
import sofdec_remux,imageio_ffmpeg
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); FF=imageio_ffmpeg.get_ffmpeg_exe()
FONT=R+'/NanumSquareNeo-dEb.ttf'
# 이름: (fps, [(시작,끝,문구,중심x,위y,크기)])
JOB={'GX_JP':(30000/1001,[(9.7,14.65,'세인트 세이야',256,350,26)])}
def img(t,sz):
    f=ImageFont.truetype(FONT,sz); d=ImageDraw.Draw(Image.new('L',(1,1)))
    x0,y0,x1,y1=d.textbbox((0,0),t,font=f,stroke_width=2); w,h=x1+8,y1+8
    im=Image.new('RGBA',(w,h)); dr=ImageDraw.Draw(im)
    sh=Image.new('RGBA',(w,h)); ImageDraw.Draw(sh).text((5,5),t,font=f,fill=(0,0,0,160),stroke_width=3,stroke_fill=(0,0,0,160))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.5)))
    dr.text((4,4),t,font=f,fill=(255,246,214,255),stroke_width=2,stroke_fill=(70,20,0,255)); return im
def burn(name,src,fps,cues,out,br):
    W=H=512; C=[(a,b,img(t,s),x,y) for a,b,t,x,y,s in cues]
    dec=subprocess.Popen([FF,'-loglevel','quiet','-i',src,'-map','0:v','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    enc=subprocess.Popen([FF,'-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-',
        '-c:v','mpeg2video','-b:v',f'{br}k','-minrate',f'{br}k','-maxrate',f'{br}k','-bufsize','1835008',
        '-g','15','-bf','2','-pix_fmt','yuv420p','-f','mpeg2video',out,'-y'],stdin=subprocess.PIPE)
    i=0
    while True:
        b=dec.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        t=i/fps; a=next((c for c in C if c[0]<=t<c[1]),None)
        if a:
            k=min(1,(t-a[0])/0.4,(a[1]-t)/0.3); ti=a[2]
            if k<1: ti=ti.copy(); ti.putalpha(ti.getchannel('A').point(lambda v:int(v*k)))
            fm=Image.frombuffer('RGB',(W,H),b,'raw','RGB',0,1).convert('RGBA'); fm.alpha_composite(ti,(a[3]-ti.width//2,a[4]))
            b=fm.convert('RGB').tobytes()
        enc.stdin.write(b); i+=1
    enc.stdin.close();dec.stdout.close();dec.wait();enc.wait(); return i
def build(name):
    fps,cues=JOB[name]; src=R+f'/work/t/{name}.SFD'; orig=open(src,'rb').read()
    sec,st,pics=sofdec_remux.analyse(orig); br=int(len(st)*8/(len(pics)/fps)/1000*0.93); m2v=R+f'/work/t/{name}.m2v'
    for _ in range(6):
        n=burn(name,src,fps,cues,m2v,br)
        try: res=sofdec_remux.remux(orig,open(m2v,'rb').read()); break
        except ValueError as e:
            if '용량' not in str(e) and '큽니다' not in str(e): raise
            br=int(br*0.93)
    assert len(res)==len(orig); os.makedirs(R+'/work/mv/ko',exist_ok=True)
    open(R+f'/work/mv/ko/{name}.SFD','wb').write(res); os.remove(m2v); print(name,n,br)

def splice(name):
    """자막 구간을 덮는 GOP 만 다시 인코딩해 원본 스트림에 끼운다(나머지는 원본 비트 그대로)."""
    from sofdec_remux import analyse,_picture_offsets,_is_reference,display_order,remux
    fps,cues=JOB[name]; src=R+f'/work/t/{name}.SFD'; orig=open(src,'rb').read()
    sec,st,pics=analyse(orig); st=bytes(st)
    from sofdec_remux import sequence_size; VW,VH=sequence_size(st)
    refs=[_is_reference(st,p) for p in pics]; disp=display_order(refs)
    Iq=[i for i,p in enumerate(pics) if ((st[p+5]>>3)&7)==1]
    def hdr(i):
        lo=pics[i-1]+4 if i else 0; c=[st.find(m,lo,pics[i]) for m in (b'\0\0\1\xb3',b'\0\0\1\xb8')]
        c=[x for x in c if x>=0]; return min(c) if c else pics[i]
    C=[(a,b,img(t,s),x,y) for a,b,t,x,y,s in cues]; video=st; out=[]
    segs=[]
    for a,b,*_ in cues:
        fa,fb=int(a*fps),int(b*fps)+1
        s=max(i for i in Iq if disp[i]<=fa); e=min([i for i in Iq if disp[i]>=fb+3]+[len(pics)])
        segs.append((s,e))
    for s,e in reversed(segs):
        D=sorted(disp[s:e]); da,db=D[0],D[-1]+1; assert D==list(range(da,db)),(name,s,e)
        bs,be=hdr(s),(hdr(e) if e<len(pics) else len(st)); osz=be-bs; br=int(osz*8/((db-da)/fps)/1000*0.9)
        for _ in range(8):
            m2v=R+f'/work/t/{name}_seg.m2v'
            dec=subprocess.Popen([FF,'-loglevel','quiet','-i',src,'-map','0:v','-vf',f"select='between(n,{da},{db-1})'",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
            enc=subprocess.Popen([FF,'-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{VW}x{VH}','-r',str(fps),'-i','-',
                '-c:v','mpeg1video','-b:v',f'{br}k','-maxrate',f'{br*2}k','-bufsize','1835008','-flags','+cgop','-sc_threshold','1000000000',
                '-g','15','-bf','2','-pix_fmt','yuv420p','-f','mpeg1video',m2v,'-y'],stdin=subprocess.PIPE)
            n=da
            while True:
                fb_=dec.stdout.read(VW*VH*3)
                if len(fb_)<VW*VH*3: break
                t=n/fps; c=next((c for c in C if c[0]<=t<c[1]),None)
                if c:
                    k=min(1,(t-c[0])/0.4,(c[1]-t)/0.3); ti=c[2]
                    if k<1: ti=ti.copy(); ti.putalpha(ti.getchannel('A').point(lambda v:int(v*k)))
                    fm=Image.frombuffer('RGB',(VW,VH),fb_,'raw','RGB',0,1).convert('RGBA'); fm.alpha_composite(ti,(c[3]-ti.width//2,c[4])); fb_=fm.convert('RGB').tobytes()
                enc.stdin.write(fb_); n+=1
            enc.stdin.close();dec.stdout.close();dec.wait();enc.wait()
            seg=open(m2v,'rb').read(); os.remove(m2v)
            if seg.endswith(b'\0\0\1\xb7'): seg=seg[:-4]
            np_=len(_picture_offsets(seg)); assert np_==e-s,(np_,e-s,n-da)
            if len(seg)<=osz: break
            br=int(br*0.9)
        SQ=bytes([0,0,1,0xb3]); GP=bytes([0,0,1,0xb8]); sh=st[st.find(SQ):st.find(GP)]
        tail=video[be:]
        if not tail.startswith(bytes([0,0,1,0xb3])) and tail: seg+=sh
        video=video[:bs]+seg+tail; print(name,'seg',s,e,'frames',db-da,'size',len(seg),'/',osz,'kbps',br)
    res=remux(orig,video); assert len(res)==len(orig)
    open(R+f'/work/mv/ko/{name}.SFD','wb').write(res)

if __name__=='__main__':
    for n in sys.argv[1:]: splice(n)
