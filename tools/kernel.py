import struct,subprocess,sys
K='f6f00f9369bb19855b9a3d0a69e15a2d'; IV='661f05d1599967135b86e82e2377b58d'
def aes(m,b): return subprocess.run(['/usr/bin/openssl','enc',m,'-aes-128-cbc','-nopad','-K',K,'-iv',IV],input=b,capture_output=True,check=True).stdout
def tags(o):
    off=0x14; r=[]
    while off<len(o):
        tot,ds=struct.unpack('<II',o[off+4:off+12]); r.append((o[off:off+4],o[off:off+tot],ds)); off+=tot
    return r
def dec(f,out):
    t,b,ds=tags(open(f,'rb').read())[0]; assert t==b'ATAD'; d=b[12:]; n=len(d)//16*16
    open(out,'wb').write((aes('-d',d[:n])+d[n:])[:ds])
if sys.argv[1]=='d': dec(sys.argv[2],sys.argv[3])
else:
    o=open(sys.argv[2],'rb').read(); tg=tags(o); pay=open(sys.argv[3],'rb').read(); ds=len(pay)
    p=pay+b'\0'*((-(12+ds))%4); n=len(p)//16*16; e=aes('-e',p[:n])+p[n:]; assert len(e)==len(p)
    data=tg[0][0]+struct.pack('<II',12+len(p),ds)+e; body=data+b''.join(x[1] for x in tg[1:])
    sig=len(data)+sum(len(x[1]) for x in tg[1:3])
    open(sys.argv[4],'wb').write(o[:4]+struct.pack('<III',20+len(body),len(body),sig)+o[16:20]+body)
