"""텍스트 세그먼트 <-> 번역용 문자열
{0}{1}=\n, {0}{4}=<W>, {0}{6}=<P>, {0}{b}=<B>, 끝 {0}{ff}=<E>, 루비 [본문|루비]
기타 {0}op args → <op:a,b>"""
import struct,re
ARGC={1:0,4:0,6:0,0xb:0,7:1,0x13:2,0x14:2,0x16:2,0xc8:2,0xc9:3,0x17:3}
NL='\\n'
NAMED={1:NL,4:'<W>',6:'<P>',0xb:'<B>'}
def seg2t(b):
    u=struct.unpack(f'<{len(b)//2}H',b); o=[]; i=0
    while i<len(u):
        c=u[i]
        if c==0:
            op=u[i+1]
            if op==0xff: o.append('<E>'); i+=2; continue
            if op==0x64:
                n=u[i+2]; base=''.join(map(chr,u[i+3:i+3+n])); m=u[i+3+n]; rb=''.join(map(chr,u[i+4+n:i+4+n+m]))
                o.append(f'[{base}|{rb}]'); i+=4+n+m; continue
            if op in NAMED: o.append(NAMED[op]); i+=2; continue
            if op in ARGC:
                a=u[i+2:i+2+ARGC[op]]; o.append('<%x:%s>'%(op,','.join('%x'%x for x in a))); i+=2+ARGC[op]; continue
            if op==0: o.append('<0>'); i+=1; continue   # 단독 0 (디버그 텍스트 등)
            o.append('<0>'); i+=1; continue
        if c<0x20 or c in (0x3c,0x3e,0x5b,0x5d,0x7c,0x5c) or 0xe000<=c<0xf900: o.append('<#%x>'%c)
        else: o.append(chr(c))
        i+=1
    return ''.join(o)
TOK=re.compile(r'<E>|<W>|<P>|<B>|<0>|\\n|<#[0-9a-f]+>|<[0-9a-f]+:[0-9a-f,]*>|\[[^\]|]*\|[^\]]*\]')
def t2seg(s):
    u=[]; p=0
    for m in TOK.finditer(s):
        u+=[ord(c) for c in s[p:m.start()]]; t=m.group(); p=m.end()
        if t=='<E>': u+=[0,0xff]
        elif t=='<W>': u+=[0,4]
        elif t=='<P>': u+=[0,6]
        elif t=='<B>': u+=[0,0xb]
        elif t=='<0>': u+=[0]
        elif t==NL: u+=[0,1]
        elif t.startswith('<#'): u.append(int(t[2:-1],16))
        elif t.startswith('['):
            base,rb=t[1:-1].split('|'); u+=[0,0x64,len(base)]+[ord(c) for c in base]+[len(rb)]+[ord(c) for c in rb]
        else:
            op,a=t[1:-1].split(':'); u+=[0,int(op,16)]+[int(x,16) for x in a.split(',') if x]
    u+=[ord(c) for c in s[p:]]
    return struct.pack(f'<{len(u)}H',*u)
def ctrl(s):
    """번역 검증용 제어 토큰 목록(줄바꿈·루비 제외)"""
    return [t for t in TOK.findall(s) if t!=NL and not t.startswith('[')]
