import struct,sys
ISO='Saint Seiya - Sanctuary Juunikyuu-hen (Japan).iso'
AFS_LBA=298
def entries(f=None):
    f=f or open(ISO,'rb'); f.seek(AFS_LBA*2048); h=f.read(8); n=struct.unpack('<I',h[4:])[0]
    t=f.read(8*n+8); ents=[struct.unpack_from('<II',t,8*i) for i in range(n)]
    no,ns=struct.unpack_from('<II',t,8*n)
    if no==0:
        # search name table pointer just before first file
        f.seek(AFS_LBA*2048+ents[0][0]-8); no,ns=struct.unpack('<II',f.read(8))
    names=[]
    if no:
        f.seek(AFS_LBA*2048+no); nt=f.read(ns)
        for i in range(n): names.append(nt[48*i:48*i+32].split(b'\0')[0].decode('latin1'))
    return ents,names,(no,ns)
if __name__=='__main__':
    e,nm,t=entries(); print(len(e),t)
    for i,(o,s) in enumerate(e): print(i,hex(o),s,nm[i] if nm else '')
