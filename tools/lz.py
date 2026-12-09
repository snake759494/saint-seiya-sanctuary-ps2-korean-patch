"""CMPS = Okumura LZSS (N=4096, F=18, THRESHOLD=2, 0 채움, r=0xFEE)"""
import struct
OVL=False; WRAP=False
def dec(b):
    assert b[:4]==b'CMPS'
    size=struct.unpack_from('<I',b,8)[0]
    ring=bytearray(4096); r=0xfee; out=bytearray(); p=16; flags=0
    while len(out)<size:
        flags>>=1
        if not flags&0x100:
            flags=b[p]|0xff00; p+=1
        if flags&1:
            c=b[p]; p+=1; out.append(c); ring[r]=c; r=(r+1)&0xfff
        else:
            i=b[p]|((b[p+1]&0xf0)<<4); j=(b[p+1]&0xf)+3; p+=2
            for k in range(j):
                c=ring[(i+k)&0xfff]; out.append(c); ring[r]=c; r=(r+1)&0xfff
    return bytes(out[:size])
def enc(data, typ=1):
    """해시 체인으로 탐색하는 탐욕 LZSS"""
    N=4096;F=18
    n=len(data); out=bytearray(struct.pack('<4sIII',b'CMPS',typ,n,0))
    # 가상 버퍼: 앞에 0 4078개 (r=0xfee) 를 붙여 처리
    pre=0xfee; buf=bytes(pre)+data
    head={}; prev=[0]*len(buf)
    def ins(pos):
        if pos+3<=len(buf):
            k=buf[pos:pos+3]; prev[pos]=head.get(k,-1); head[k]=pos
    for q in range(max(0,pre-N+F),pre): ins(q)
    pos=pre; end=len(buf)
    while pos<end:
        fl_i=len(out); out.append(0); fl=0
        for bit in range(8):
            if pos>=end: break
            best=0;bpos=0
            if pos+3<=end:
                c=head.get(buf[pos:pos+3],-1); tries=0
                lim=min(F,end-pos)
                while c>=pre and pos-c<N-F and tries<256:  # 앞 0영역 참조 금지
                    l=3
                    while l<lim and buf[c+l]==buf[pos+l]: l+=1
                    if OVL and l>pos-c: l=pos-c          # 겹치는 복사 금지
                    ri=c&0xfff
                    if WRAP and ri+l>0x1000: l=0x1000-ri   # 링 끝 넘는 참조 금지
                    if l>best and l>=3:
                        best=l;bpos=c
                        if l==lim: break
                    c=prev[c]; tries+=1
            if best>=3:
                ri=(bpos)&0xfff  # 링 위치 = 버퍼위치 mod 4096 (pre=0xfee 이므로 버퍼0 = 링0)
                out+=bytes([ri&0xff,((ri>>4)&0xf0)|(best-3)])
                for q in range(pos,pos+best): ins(q)
                pos+=best
            else:
                fl|=1<<bit; out.append(buf[pos]); ins(pos); pos+=1
        out[fl_i]=fl
    return bytes(out)
