import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from afs import *; import lz
f=open(ISO,'rb'); e,nm,_=entries(f)
for i,(o,s) in enumerate(e):
    if nm[i].lower().endswith('.adx'): continue
    f.seek(AFS_LBA*2048+o); b=f.read(s)
    if b[:4]==b'CMPS': b=lz.dec(b)
    open(f'work/raw/{i:04d}_{nm[i]}','wb').write(b)
