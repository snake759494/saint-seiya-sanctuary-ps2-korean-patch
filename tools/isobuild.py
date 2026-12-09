"""한글판 ISO 생성. mods: {afs번호: 압축 전 바이트}, elf: 새 ELF 바이트
AFS 항목은 제자리에 들어가면 덮어쓰고, 크면 AFS 끝에 덧붙임.
AFS 뒤의 파일들은 그만큼 뒤로 옮기고 디렉터리 레코드를 갱신."""
import os,sys,struct,shutil;sys.path.insert(0,os.path.dirname(__file__))
from afs import ISO,AFS_LBA,entries
import isols,lz,lzopt
OUT='Saint Seiya - Sanctuary Juunikyuu-hen (Korean).iso'
def build(mods,elf=None,orig_cmps=None):
    src=open(ISO,'rb'); e,nm,(nto,nts)=entries(src)
    fl=isols.files(ISO)
    afs_rec=[x for x in fl if x[0].startswith('/DATA/AFSDATA')][0]
    afs_size=afs_rec[2]; afs_end_lba=AFS_LBA+(afs_size+2047)//2048
    # 새 데이터 준비
    newe=list(e); appended=bytearray(); place={}
    for i,raw in sorted(mods.items()):
        src.seek(AFS_LBA*2048+e[i][0]); h=src.read(4)
        # 원본보다 작아지면 부팅이 멈춤 → 끝을 0으로 채워 원래 크기 이상 유지
        src.seek(AFS_LBA*2048+e[i][0]); ob=src.read(e[i][1])
        olen=len(lz.dec(ob)) if h==b'CMPS' else len(ob)
        if len(raw)<olen:
            pl=len(raw); raw=bytearray(raw)+bytes(olen-pl)
            if raw[:4]==b'FJF\0':
                n=struct.unpack_from('<H',raw,4)[0]; h0=8+4*n
                if h0+4<=len(raw) and struct.unpack_from('<I',raw,h0)[0]==pl: struct.pack_into('<I',raw,h0,olen)
            raw=bytes(raw)
        data=lzopt.enc(raw) if h==b'CMPS' else raw
        # 게임은 원래 섹터 수로 읽음 → 크기를 원본 이상·원래 섹터 수 이하로
        if len(data)<e[i][1]: data=data+bytes(e[i][1]-len(data))
        assert (len(data)+2047)//2048==(e[i][1]+2047)//2048,('섹터 수 초과',i,len(data),e[i][1])
        o,s=e[i]
        slot=(e[i+1][0] if i+1<len(e) else nto)-o
        if len(data)<=slot: place[i]=(o,data); newe[i]=(o,len(data))
        else:
            no=(os.path.getsize(ISO)+2047)//2048*2048-AFS_LBA*2048+len(appended)  # ISO 맨 끝(뒤쪽 파일 이동 시 부팅 불가)
            appended+=data; appended+=bytes((-len(appended))%2048)
            place[i]=(no,data); newe[i]=(no,len(data))
    new_afs_size=afs_size
    shift=0
    # 출력 ISO: 원본 복사 후 수정
    tmp=OUT+'.tmp'
    total=os.path.getsize(ISO)
    with open(tmp,'wb') as out:
        src.seek(0)
        while True:
            b=src.read(64<<20)
            if not b: break
            out.write(b)
        out.write(bytes((-out.tell())%2048)); out.write(appended)
        # 엔트리 쓰기
        for i,(o,data) in place.items():
            out.seek(AFS_LBA*2048+o); out.write(data)
            if o<afs_size:
                slot=(e[i+1][0] if i+1<len(e) else nto)-o
                out.write(bytes(slot-len(data)))
        # AFS 표
        out.seek(AFS_LBA*2048+8)
        for o,s in newe: out.write(struct.pack('<II',o,s))
        # 이름표의 크기 갱신
        # (+44 필드는 크기가 아니므로 건드리지 않음)
        # 디렉터리 레코드
        for name,lba,size,rp in fl:
            nl,ns=lba,size
            if name==afs_rec[0]: ns=new_afs_size
            elif lba>=afs_end_lba: nl=lba+shift
            if name.startswith('/SLPS') and elf is not None:
                ns=len(elf)
            if (nl,ns)!=(lba,size):
                out.seek(rp+2); out.write(struct.pack('<I',nl)+struct.pack('>I',nl)+struct.pack('<I',ns)+struct.pack('>I',ns))
        if elf is not None:
            slps=[x for x in fl if x[0].startswith('/SLPS')][0]
            nl=slps[1]+shift; assert (len(elf)+2047)//2048<=(slps[2]+2047)//2048
            out.seek(nl*2048); out.write(elf)
        # PVD 볼륨 크기
        out.seek(0,2); vs=out.tell()//2048
        out.seek(16*2048+80); out.write(struct.pack('<I',vs)+struct.pack('>I',vs))
    os.replace(tmp,OUT)
    print('built',OUT,'appended',len(appended))
