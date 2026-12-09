import sys,glob,os,re,struct;sys.path.insert(0,os.path.dirname(__file__));from fjf import *
jp=re.compile(r'[\u3041-\u30ff\u4e00-\u9fff]')
def walk(b,path,cb):
    if b[:4]==b'FJF\0':
        try: p=fjf_parse(b)
        except Exception: return
        if not p['n'] or p['offs'][0]<8 or any(o>len(b) for o in p['offs']): return
        for k,it in enumerate(p['items']):
            if len(it)<len(b): walk(it,path+[k],cb)
    elif is_textA(b):
        try: segs,tail=textA_parse(b)
        except Exception: return
        ss=[seg2str(s) for s in segs]
        if any(jp.search(x) for x in ss): cb(path,ss)
def files():
    for fn in sorted(glob.glob('work/raw/*')):
        if re.search(r'\.(tpl|tm2|gmi|adx|jnt|gli|glc)$',fn,re.I): continue
        yield fn
if __name__=='__main__':
    tot=0;totc=0
    for fn in files():
        def cb(path,ss):
            global tot,totc
            c=sum(len(x) for x in ss); tot+=len(ss); totc+=c; print(os.path.basename(fn),path,len(ss),c)
        walk(open(fn,'rb').read(),[],cb)
    print(tot,totc)
