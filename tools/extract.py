import sys,os,re
sys.path.insert(0,os.path.dirname(__file__))
from afs import *
f=open(ISO,'rb'); e,nm,_=entries(f)
pat=re.compile(sys.argv[1]) if len(sys.argv)>1 else re.compile(r'(?!.*\.adx$)')
for i,(o,s) in enumerate(e):
    if pat.match(nm[i]):
        f.seek(AFS_LBA*2048+o); open(f'work/afs/{i:04d}_{nm[i]}','wb').write(f.read(s))
