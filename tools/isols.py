import struct,glob,sys
def files(fn=None):
    f=open(fn or glob.glob('*(Japan).iso')[0],'rb')
    f.seek(16*2048); pvd=f.read(2048)
    out=[]
    def rd(lba,n,path,depth):
        f.seek(lba*2048); d=f.read(n); p=0
        while p<n:
            l=d[p]
            if l==0:
                p=(p//2048+1)*2048; continue
            a=struct.unpack_from('<I',d,p+2)[0]; s=struct.unpack_from('<I',d,p+10)[0]
            fl=d[p+25]; nm=d[p+33:p+33+d[p+32]].decode('latin1')
            rp=lba*2048+p
            p+=l
            if nm in('\0','\1'): continue
            if fl&2: rd(a,s,path+nm+'/',depth+1)
            else: out.append((path+nm,a,s,rp))
    rd(struct.unpack_from('<I',pvd,158)[0],struct.unpack_from('<I',pvd,166)[0],'/',0)
    return out
if __name__=='__main__':
    for x in files(): print(*x)
