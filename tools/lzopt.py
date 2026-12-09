"""CMPS 최적 파싱 압축 (원래 섹터 수 안에 맞추기용). 비용: 리터럴 9비트, 참조 17비트."""
import struct
def enc(data, typ=1, depth=64):
    N=4096;F=18;pre=0xfee
    buf=bytes(pre)+data; n=len(buf); end=n
    head={}; prev=[-1]*n
    # 각 위치의 최장 일치 (모든 길이 3..best 사용 가능 - 같은 위치에서 짧게 자르면 됨)
    ml=[0]*n; mp=[0]*n
    for q in range(max(0,pre-N+F),pre):
        k=buf[q:q+3]; prev[q]=head.get(k,-1); head[k]=q
    for pos in range(pre,end):
        best=0;bp=0
        if pos+3<=end:
            k=buf[pos:pos+3]; c=head.get(k,-1); t=0; lim=min(F,end-pos)
            while c>=0 and pos-c<N-F and t<depth:
                l=3
                while l<lim and buf[c+l]==buf[pos+l]: l+=1
                if l>best: best=l;bp=c
                if l==lim: break
                c=prev[c]; t+=1
            prev[pos]=head.get(k,-1); head[k]=pos
        ml[pos]=best; mp[pos]=bp
    # DP (뒤에서부터)
    L=end-pre; cost=[0]*(L+1); ch=[0]*(L+1)
    for i in range(L-1,-1,-1):
        p=i+pre; bc=cost[i+1]+9; bl=1
        m=ml[p]
        for l in range(3,m+1):
            v=cost[i+l]+17
            if v<bc: bc=v;bl=l
        cost[i]=bc; ch[i]=bl
    out=bytearray(struct.pack('<4sIII',b'CMPS',typ,len(data),0))
    i=0
    while i<L:
        fi=len(out); out.append(0); fl=0
        for bit in range(8):
            if i>=L: break
            l=ch[i]; p=i+pre
            if l==1: fl|=1<<bit; out.append(buf[p]); i+=1
            else:
                ri=mp[p]&0xfff; out+=bytes([ri&0xff,((ri>>4)&0xf0)|(l-3)]); i+=l
        out[fi]=fl
    return bytes(out)
