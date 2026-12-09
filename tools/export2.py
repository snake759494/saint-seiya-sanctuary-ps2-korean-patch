"""누락분(언어블록 외 항목) → trans/ja2.tsv, 번호 3000부터"""
import sys,os,re,struct;sys.path.insert(0,os.path.dirname(__file__))
import fjf,textio,build
from walk import jp,files
tr=build.load_tr(); seen={}; rows=[]
def rb(b,bn,path,inlang=False):
    if b[:4]==b'FJF\0':
        try: p=fjf.fjf_parse(b)
        except Exception: return
        if not p['n'] or p['offs'][0]<8 or any(o>len(b) for o in p['offs']): return
        lang=p['n']==7 and p['hdr'][:14]==struct.pack('<7H',0,1,2,3,4,5,6) and fjf.is_textA(p['items'][0])
        for i,it in enumerate(p['items']):
            if 0<len(it)<len(b): rb(it,bn,path+[i],lang and i>0)
        return
    if fjf.is_textA(b) and not inlang:
        segs,_=fjf.textA_parse(b)
        for i,sg in enumerate(segs):
            t=textio.seg2t(sg)
            if t not in tr and jp.search(t) and t not in seen:
                seen[t]=1; rows.append((bn,'/'.join(map(str,path)),i,t))
for fn in files(): rb(open(fn,'rb').read(),os.path.basename(fn),[])
if os.path.exists('trans/ja2.tsv'): sys.exit('ja2.tsv 이미 있음')
with open('trans/ja2.tsv','w',encoding='utf-8') as f:
    for k,(bn,p,i,t) in enumerate(rows): f.write(f'{3000+k}\t{bn}\t{p}\t{i}\t{t}\n')
print(len(rows),sum(len(r[3]) for r in rows))
import collections;print(collections.Counter(r[0] for r in rows).most_common(30))
