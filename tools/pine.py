"""PCSX2 PINE 메모리 읽기/쓰기"""
import socket,struct
PORT=28053
class P:
    def __init__(s): s.k=socket.create_connection(('127.0.0.1',PORT),5)
    def cmd(s,b):
        s.k.sendall(struct.pack('<I',len(b)+4)+b);r=b''
        while len(r)<4 or len(r)<struct.unpack('<I',r[:4])[0]: r+=s.k.recv(65536)
        assert r[4]==0,r[:8];return r[5:]
    def read(s,a,n):
        o=b''
        while n>0:
            c=min(n//8+1,5000);o+=s.cmd(b''.join(struct.pack('<BI',3,a+8*i) for i in range(c)));a+=8*c;n-=8*c
        return o
    def write(s,a,d):
        for k in range(0,len(d),4000): s.cmd(b''.join(struct.pack('<BIB',4,a+k+i,v) for i,v in enumerate(d[k:k+4000])))
def mem(): return P().read(0x100000,0x1f00000)[:0x1f00000]
