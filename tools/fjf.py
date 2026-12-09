"""FJF 컨테이너 / 텍스트 블록(형식 A) 파서·재구성"""
import struct,re
def fjf_parse(b):
    assert b[:4]==b'FJF\0'
    n,fl=struct.unpack_from('<HH',b,4); offs=list(struct.unpack_from(f'<{n}I',b,8))
    hdr_end=offs[0] if n else len(b)
    ends=offs[1:]+[len(b)]
    items=[b[o:e] for o,e in zip(offs,ends)]
    return dict(n=n,fl=fl,hdr=b[8+4*n:hdr_end],items=items,offs=offs)
def fjf_build(p,items,align=0x10):
    n=len(items); hdrlen=8+4*n+len(p['hdr'])
    out=bytearray(b'FJF\0'+struct.pack('<HH',n,p['fl'])+bytes(4*n)+p['hdr'])
    assert len(out)==p['offs'][0]
    offs=[]
    for k,it in enumerate(items):
        while len(out)%align: out.append(0)
        offs.append(len(out)); out+=it
    # 원본처럼 마지막 항목 뒤 패딩 유지
    while len(out)%align: out.append(0)
    struct.pack_into(f'<{n}I',out,8,*offs)
    # 헤더 꼬리 첫 u32가 파일 전체 크기인 형식이면 갱신
    ol=p['offs'][-1]+len(p['items'][-1]) if n else 0
    h0=8+4*n
    if len(p['hdr'])>=4 and struct.unpack_from('<I',p['hdr'],0)[0] in (ol,(ol+15)//16*16):
        struct.pack_into('<I',out,h0,len(out))
    return bytes(out)
def is_textA(b):
    if len(b)<6: return False
    n=struct.unpack_from('<H',b,0)[0]
    if n==0 or 2*(n+1)>len(b): return False
    offs=struct.unpack_from(f'<{n}H',b,2)
    if offs[0]!=n+1: return False
    if any(offs[i]>offs[i+1] for i in range(n-1)): return False
    if offs[-1]*2>=len(b): return False
    # 각 문자열은 0000 ff00 으로 끝나야
    for i in range(n):
        e=(offs[i+1]*2 if i+1<n else None)
        seg=b[offs[i]*2:e] if e else b[offs[i]*2:]
        if e and not any(seg[k:k+4]==b'\0\0\xff\0' for k in range(0,len(seg)-3,2)): return False
    return True
def textA_parse(b):
    n=struct.unpack_from('<H',b,0)[0]; offs=struct.unpack_from(f'<{n}H',b,2)
    segs=[]
    for i in range(n):
        s=offs[i]*2; e=offs[i+1]*2 if i+1<n else None
        if e is None:
            # 마지막: 0000 ff00 까지
            k=s
            while b[k:k+4]!=b'\0\0\xff\0': k+=2
            e=k+4
        segs.append(b[s:e])
    tail=b[e:]
    return segs,tail
def textA_build(segs,tail):
    n=len(segs); out=bytearray(struct.pack('<H',n)+bytes(2*n)); offs=[]
    for s in segs:
        offs.append(len(out)//2); out+=s
    struct.pack_into(f'<{n}H',out,2,*offs)
    return bytes(out)+tail
# --- 세그먼트 <-> 편집용 문자열
def seg2str(b):
    u=struct.unpack(f'<{len(b)//2}H',b); out=''; i=0
    while i<len(u):
        c=u[i]
        if c==0 and i+1<len(u) and u[i+1]==0x64:
            n=u[i+2]; base=''.join(map(chr,u[i+3:i+3+n])); m=u[i+3+n]; rb=''.join(map(chr,u[i+4+n:i+4+n+m]))
            out+=f'[{base}|{rb}]'; i+=4+n+m; continue
        if c==0 and i+1<len(u) and u[i+1]==0xff: out+='{E}'; i+=2; continue
        if c<0x20 or c in (0xff,) or 0xe000<=c<0xf900: out+='{%x}'%c
        elif c in (0x7b,0x7d,0x5b,0x5d,0x7c): out+='{%x}'%c
        elif c==0x0a: out+='\n'
        else: out+=chr(c)
        i+=1
    return out
def str2seg(s):
    u=[]; i=0
    while i<len(s):
        ch=s[i]
        if ch=='{':
            j=s.index('}',i); t=s[i+1:j]
            if t=='E': u+=[0,0xff]
            else: u.append(int(t,16))
            i=j+1; continue
        if ch=='[':
            j=s.index(']',i); base,rb=s[i+1:j].split('|')
            u+=[0,0x64,len(base)]+[ord(c) for c in base]+[len(rb)]+[ord(c) for c in rb]; i=j+1; continue
        u.append(ord(ch)); i+=1
    return struct.pack(f'<{len(u)}H',*u)
