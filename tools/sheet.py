"""FJF/TIM 그림을 재귀로 찾아 PNG로 저장: python sheet.py 패턴 출력폴더"""
import sys,os,glob,re;sys.path.insert(0,os.path.dirname(__file__))
from fjf import fjf_parse; import tim
def walk(b,path,cb):
    if b[:4] in (b'TIM2',b'TIM3'): cb(path,b); return
    if b[:4]==b'FJF\0':
        try: p=fjf_parse(b)
        except Exception: return
        if not p['n'] or p['offs'][0]<8: return
        for k,it in enumerate(p['items']):
            if 0<len(it)<len(b): walk(it,path+[k],cb)
if __name__=='__main__':
    pat=re.compile(sys.argv[1]); od=sys.argv[2]; os.makedirs(od,exist_ok=True)
    for fn in sorted(glob.glob('work/raw/*')):
        bn=os.path.basename(fn)
        if not pat.search(bn): continue
        def cb(path,b):
            for j,h in enumerate(tim.pics(b)):
                try: im=tim.decode(b,h)
                except Exception as e: print('fail',bn,path,e); continue
                bg=im.copy(); 
                from PIL import Image
                c=Image.new('RGBA',im.size,(40,40,90,255)); c.alpha_composite(im)
                c.convert('RGB').save(f"{od}/{bn}_{'_'.join(map(str,path))}_{j}.png")
        walk(open(fn,'rb').read(),[],cb)
