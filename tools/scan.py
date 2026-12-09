import glob,re,os,sys
pat=re.compile(rb'(?:(?:[\x41-\x96\xa1-\xfc]\x30|[\x00-\xff][\x4e-\x9f]|[\x20-\x7e]\x00|[\x01-\x5e\x60-\x9f]\xff|[\x00-\x0c\x10-\x1f]\x30|[\x10-\x26]\x20)){2,}')
res={}
for fn in sorted(glob.glob('work/raw/*')):
    d=open(fn,'rb').read(); cnt=0; ex=[]
    for m in pat.finditer(d):
        st=m.start()
        if st%2: st+=1
        s=d[st:m.end()-((m.end()-st)%2)].decode('utf-16le','replace')
        kana=len(re.findall(r'[\u3041-\u3093\u30a1-\u30f6\u30fc]',s))
        if kana>=2 and kana*3>=len(s):
            cnt+=1; ex.append(s[:24])
    if cnt: res[os.path.basename(fn)]=(cnt,ex[:3])
for k,v in res.items(): print(k,v)
