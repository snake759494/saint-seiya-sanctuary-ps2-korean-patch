"""PNG 폴더 → 라벨 붙인 몽타주: python montage.py 폴더 패턴 출력.png [최대폭]"""
import sys,glob,os,re
from PIL import Image,ImageDraw
d,pat,out=sys.argv[1:4]; W=int(sys.argv[4]) if len(sys.argv)>4 else 1400
fs=[f for f in sorted(glob.glob(d+'/*.png')) if re.search(pat,os.path.basename(f))]
x=y=0;rowh=0;pl=[]
for f in fs:
    im=Image.open(f)
    if im.width>W: im=im.resize((W,im.height*W//im.width))
    if x+im.width>W: x=0;y+=rowh+14;rowh=0
    pl.append((x,y,im,os.path.basename(f)[:-4])); x+=im.width+6; rowh=max(rowh,im.height)
H=y+rowh+14; c=Image.new('RGB',(W,H),(0,0,0)); dr=ImageDraw.Draw(c)
for x,y,im,n in pl: c.paste(im,(x,y+12)); dr.text((x,y),n[-28:],fill=(255,255,0))
c.save(out); print(out,c.size)
