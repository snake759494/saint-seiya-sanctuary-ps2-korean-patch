"""한글판 빌드: python tools/build.py [--noiso]"""
import sys,os,re,struct,glob;sys.path.insert(0,os.path.dirname(__file__))
import fjf,textio,font,isobuild
from walk import jp
from PIL import ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load_tr():
    ja={};ko={}
    for jf in glob.glob(f'{ROOT}/trans/ja.tsv')+glob.glob(f'{ROOT}/trans/ja2.tsv'):
        for l in open(jf,encoding='utf-8'):
            k,bn,p,i,t=l.rstrip('\n').split('\t'); ja[int(k)]=t
    for fn in sorted(glob.glob(f'{ROOT}/trans/ko/*.tsv')):
        for l in open(fn,encoding='utf-8'):
            if not l.strip() or l.startswith('#'): continue
            k,t=l.rstrip('\n').split('\t',1); ko[int(k)]=t
    # 폰트에 없는 반각 기호 → 전각 (태그 밖만)
    FW=str.maketrans({':':'：','+':'＋','·':'・','~':'～'})
    fw=lambda t: ''.join(x if x.startswith('<') else x.translate(FW) for x in re.split(r'(<[^>]*>)',t))
    return {ja[k]:fw(t) for k,t in ko.items() if k in ja}
def fix_tail(j,k):
    # 원문 마지막 <E> 뒤 꼬리(공백 등) 유지
    m=re.search(r'(<E>)([^<]*)$',j)
    if m and m.group(2) and not k.endswith(m.group(2)): k=k+m.group(2)
    return k
def rebuild(b,tr,stat):
    if b[:4]==b'FJF\0':
        try: p=fjf.fjf_parse(b)
        except Exception: return b
        if not p['n'] or p['offs'][0]<8 or any(o>len(b) for o in p['offs']): return b
        items=[rebuild(it,tr,stat) if 0<len(it)<len(b) else it for it in p['items']]
        if items==p['items']: return b
        # 언어 블록: 0번이 텍스트면 나머지도 0번으로
        if p['n']==7 and p['hdr'][:14]==struct.pack('<7H',0,1,2,3,4,5,6) and fjf.is_textA(p['items'][0]):
            items=[items[0]]*7
        return fjf.fjf_build(p,items)
    if fjf.is_textA(b):
        segs,tail=fjf.textA_parse(b); ch=False; out=[]
        for sg in segs:
            t=textio.seg2t(sg)
            if t in tr:
                out.append(textio.t2seg(fix_tail(t,tr[t]))); ch=True; stat['ok']+=1
            else:
                if jp.search(t): stat['miss']+=1
                out.append(sg)
        return fjf.textA_build(out,tail) if ch else b
    return b
def main():
    tr=load_tr(); stat={'ok':0,'miss':0}; mods={}
    names={}
    for fn in sorted(glob.glob(f'{ROOT}/work/raw/*')):
        bn=os.path.basename(fn)
        if re.search(r'\.(tpl|tm2|gmi|adx|jnt|gli|glc)$',bn,re.I): continue
        b=open(fn,'rb').read(); nb=rebuild(b,tr,stat)
        if nb!=b: mods[int(bn[:4])]=nb
    # 사용 글자
    chars=set()
    for t in tr.values():
        chars|={c for c in re.sub(r'<[^>]*>','',t) if '\uac00'<=c<='\ud7a3'}
    chars|=set('예아니요')
    elf=bytearray(open(f'{ROOT}/work/SLPS_254.76','rb').read())
    raw=open(f'{ROOT}/work/raw/4128_font.bin','rb').read()
    newfont=font.build(raw,elf,sorted(chars))
    mods[4128]=newfont
    # ELF 문자열: はい/いいえ
    i=elf.find('はい'.encode('utf-16le')+b'\0\0'); elf[i:i+4]='예　'.encode('utf-16le')[:4]
    i=elf.find('いいえ'.encode('utf-16le')); elf[i:i+6]='아니요'.encode('utf-16le')
    import images
    images.apply(mods)
    print('text',stat,'hangul',len(chars),'mods',len(mods))
    if '--noiso' not in sys.argv:
        isobuild.build(mods,bytes(elf))
        # 동영상(같은 크기로 다시 다중화한 SFD)을 원래 자리에 덮어쓰기
        import isols
        for p,a,sz,_ in isols.files(isobuild.OUT):
            n=p.split('/')[-1].split(';')[0]; f=f'{ROOT}/work/mv/ko/{n}'
            if os.path.exists(f):
                d=open(f,'rb').read(); assert len(d)==sz,n
                with open(isobuild.OUT,'r+b') as o: o.seek(a*2048); o.write(d)
                print('movie',n)
if __name__=='__main__': main()
