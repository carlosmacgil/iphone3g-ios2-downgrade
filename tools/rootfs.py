# Starts from Apple's own (decrypted) UDIF and rewrites only the chunks touched by the patched files, keeping its layout.
# iPhone OS 2.2.1 asr segfaults on UDIFs rebuilt from scratch. Usage: rootfs.py encrypted.dmg raw.dmg patched_dir original_dir key_hex out.dmg
import sys,struct,hmac,hashlib,subprocess,plistlib,zlib,base64,re,array
enc,rawf,new,old,key,out=sys.argv[1:7]; K=bytes.fromhex(key)
raw=bytearray(open(rawf,'rb').read()); vh=raw[1024:1536]; assert vh[:2]==b'HX'; bsz=struct.unpack('>I',vh[40:44])[0]; print('HFS block size',bsz)
touched=set()
for f in('private/etc/fstab','System/Library/Lockdown/Services.plist','usr/libexec/lockdownd','System/Library/Caches/com.apple.kernelcaches/kernelcache.s5l8900x'):
  a=open(old+'/'+f,'rb').read(); b=open(new+'/'+f,'rb').read(); nb=(len(a)+bsz-1)//bsz; assert len(b)<=nb*bsz,f
  # catalog record: logical size, clump, blocks, single extent
  hits=[]; pat=struct.pack('>Q',len(a)); p=raw.find(pat)
  while p>=0:
    cl,tb,sb,bc=struct.unpack('>IIII',raw[p+8:p+24])
    if tb==nb and bc==nb and sb and raw[sb*bsz:sb*bsz+len(a)]==a: hits.append((p,sb))
    p=raw.find(pat,p+1)
  assert len(hits)==1,(f,hits); p,sb=hits[0]; raw[p:p+8]=struct.pack('>Q',len(b)); o=sb*bsz; raw[o:o+nb*bsz]=b.ljust(nb*bsz,b'\0')
  touched|={p//512,(p+7)//512}|set(range(o//512,(o+nb*bsz)//512)); print('patched',f,len(a),'->',len(b),'block',sb)
h=open(enc,'rb').read(); bs=struct.unpack('>I',h[52:56])[0]; ds,do=struct.unpack('>QQ',h[56:72]); parts=[]
for off in range(0,(ds+bs-1)//bs): parts.append(off)
def aes(iv,c):
  import ctypes
  L=aes.L; o=ctypes.create_string_buffer(len(c)); m=ctypes.c_size_t(); r=L.CCCrypt(1,0,0,K[:16],16,iv,c,len(c),o,len(c),ctypes.byref(m)); assert r==0; return o.raw
import ctypes; aes.L=ctypes.CDLL('/usr/lib/libSystem.B.dylib'); aes.L.CCCrypt.argtypes=[ctypes.c_uint32]*3+[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
U=b''.join(aes(hmac.new(K[16:],struct.pack('>I',i),hashlib.sha1).digest()[:16],h[do+i*bs:do+(i+1)*bs]) for i in parts)[:ds]
k=bytearray(U[-512:]); assert k[:4]==b'koly'; xo,xl=struct.unpack('>QQ',k[0xd8:0xe8]); xml=U[xo:xo+xl]; R=plistlib.loads(xml)['resource-fork']
def runs(D): n=struct.unpack('>I',D[200:204])[0]; return [list(struct.unpack('>IIQQQQ',D[204+40*i:244+40*i])) for i in range(n)]
oraw=open(rawf,'rb').read()
def crc(rs,src,skip):
  c=0
  for r in rs:
    if r[0]in(0x7ffffffe,0xffffffff) or (skip and r[0]==2): continue
    c=zlib.crc32(src[r[2]*512:(r[2]+r[3])*512],c)
  return c
H=[e for e in R['blkx'] if e['ID']=='4'][0]; D=bytearray(H['Data']); rs=runs(D); want=struct.unpack('>I',D[72:76])[0]
for sk in(0,1): print('apple crc',hex(want),'computed',hex(crc(rs,oraw,sk)),'(zero runs skipped)' if sk else '')
sk=[s for s in(0,1) if crc(rs,oraw,s)==want]; assert sk,'cannot reproduce Apple CRC'; sk=sk[0]
data=bytearray(U[:rs[0][4]]); ch=0
for r in rs:
  s,n=r[2],r[3]; blob=U[r[4]:r[4]+r[5]]
  if r[0]in(1,0x80000005) and any(x in touched for x in range(s,s+n)):
    pl=bytes(raw[s*512:(s+n)*512]); z=zlib.compress(pl,9); ch+=1
    if len(z)<n*512: r[0],blob=0x80000005,z
    else: r[0],blob=1,pl
  elif r[0]==2: assert not any(raw[s*512:(s+n)*512])
  r[4],r[5]=len(data),len(blob); data+=blob
print('chunks rewritten',ch,'of',len(rs))
for i,r in enumerate(rs): D[204+40*i:244+40*i]=struct.pack('>IIQQQQ',*r)
D[72:76]=struct.pack('>I',crc(rs,raw,sk))
def b64(x): return re.sub(rb'\s',b'',base64.b64encode(bytes(x)))
def repl(xml,o,n):
  # find the <data> with the same content and keep its line width
  for m in re.finditer(rb'(<data>\s*)([A-Za-z0-9+/=\s]+?)(\s*</data>)',xml):
    if re.sub(rb'\s',b'',m[2])==b64(o):
      e=b64(n); assert len(e)==len(b64(o)); it=iter(e); body=bytes(c if c in b' \t\r\n' else next(it) for c in m[2]); return xml[:m.start(2)]+body+xml[m.end(2):]
  raise SystemExit('data block not found')
xml=repl(xml,H['Data'],D)
# the last blkx (Apple_Free) points at the end of the data
L=[e for e in R['blkx'] if e['ID']=='5'][0]; Q=bytearray(L['Data'])
for i,r in enumerate(runs(Q)): r[4]=len(data); Q[204+40*i:244+40*i]=struct.pack('>IIQQQQ',*r)
xml=repl(xml,L['Data'],Q)
a=array.array('I',bytes(raw)); a.byteswap(); c=0
for w in a: c=(w+((c>>31)|((c<<1)&0xffffffff)))&0xffffffff
s=c-(1<<32) if c>>31 else c
cs=[e for e in R['cSum'] if e['ID']=='2'][0]['Data']; xml=repl(xml,cs,cs[:-4]+struct.pack('<I',c))
ns=[e for e in R['nsiz'] if e['ID']=='2'][0]['Data']; assert ns.count(b'<integer>838706680</integer>')==1
nn=ns.replace(b'<integer>838706680</integer>',b'<integer>%d</integer>'%s)
for m in re.finditer(rb'(<data>)(\s*)([A-Za-z0-9+/=\s]+?)(\s*</data>)',xml):
  if re.sub(rb'\s',b'',m[3])==b64(ns):
    w=len(m[3].split()[0]); e=b64(nn); xml=xml[:m.start(3)]+m[2].join(e[i:i+w] for i in range(0,len(e),w))+xml[m.end(3):]; break
else: raise SystemExit('nsiz')
R2=plistlib.loads(xml)['resource-fork']; assert R2['nsiz'][2]['Data']==nn
k[0x20:0x28]=struct.pack('>Q',len(data)); k[0x58:0x5c]=struct.pack('>I',zlib.crc32(data)); k[0xd8:0xe8]=struct.pack('>QQ',len(data),len(xml))
k[0x168:0x16c]=struct.pack('>I',zlib.crc32(b''.join(e['Data'][72:76] for e in R2['blkx'])))
open(out,'wb').write(bytes(data)+xml+bytes(k)); print('data',xo,'->',len(data),'xml',xl,'->',len(xml),'checksum',c)
