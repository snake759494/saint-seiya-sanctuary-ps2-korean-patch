"""블록0 문자열 → trans/ja.tsv (고유 문자열, 첫 등장 파일 순)"""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from walk import *; from textio import *
import fjf
seen={}; rows=[]
def run():
    for fn in files():
        bn=os.path.basename(fn)
        def cb(path,ss,bn=bn):
            if path and path[-1]!=0: return
            b=None
        b=open(fn,'rb').read()
        def cb2(path,ss_unused,bn=bn,b=b):
            if path and path[-1]!=0: return
            blob=b
            for k in path: blob=fjf.fjf_parse(blob)['items'][k]
            segs,tail=fjf.textA_parse(blob)
            for i,sg in enumerate(segs):
                t=seg2t(sg)
                if not jp.search(t): continue
                if t not in seen:
                    seen[t]=len(rows); rows.append((bn,'/'.join(map(str,path)),i,t))
        walk(b,[],cb2)
run()
with open('trans/ja.tsv','w',encoding='utf-8') as f:
    for k,(bn,p,i,t) in enumerate(rows): f.write(f'{k}\t{bn}\t{p}\t{i}\t{t}\n')
print(len(rows),sum(len(r[3]) for r in rows))
# 왕복 검증
bad=0
for fn in files():
    b=open(fn,'rb').read()
    def cb3(path,ss):
        global bad
        blob=b
        for k in path: blob=fjf.fjf_parse(blob)['items'][k]
        segs,tail=fjf.textA_parse(blob)
        for sg in segs:
            if t2seg(seg2t(sg))!=sg: bad+=1
        if fjf.textA_build(segs,tail)!=blob: bad+=1000
    walk(b,[],cb3)
print('roundtrip bad',bad)
