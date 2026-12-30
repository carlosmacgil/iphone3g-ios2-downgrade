#!/usr/bin/env python3
"""Post-process the IPSW made by xpwn's `ipsw` tool.
usage: fix_images.py stock_dir custom_dir out_dir partition_size_mib"""
import struct, subprocess, sys
stock, custom, out, size = sys.argv[1:5]
DT_KEY = ('f60dc6fbebd1c95dbbed418a427a8175', '8271a7a08c5f50369bbad5345dcf9311')
RD_KEY = ('da010f69b0e2034b4ce7b7c90b63bad5', '29ff3d43c4001b978963dee437e25386')
VERBOSE_OLD = b'rd=md0 nand-enable-reformat=1 -progress'
VERBOSE_NEW = b'rd=md0 nand-enable-reformat=1 -v       '

def aes(mode, key, data):
    return subprocess.run(['/usr/bin/openssl', 'enc', mode, '-aes-128-cbc', '-nopad', '-K', key[0], '-iv', key[1]],
                          input=data, capture_output=True, check=True).stdout

def read(path):
    with open(path, 'rb') as f: return f.read()

def write(name, data):
    with open(f'{out}/{name}', 'wb') as f: f.write(data)

# 1. DeviceTree. Its size is not a multiple of 16: Apple leaves the last partial block in plain text.
#    `ipsw` encrypts it, which corrupts the last property and hangs the kernel. Patch Apple's file instead.
img = bytearray(read(f'{stock}/DeviceTree.n82ap.img3'))
n = struct.unpack('<I', img[28:32])[0] // 16 * 16
tree = bytearray(aes('-d', DT_KEY, bytes(img[32:32 + n])))
for off, old, new in ((0x30, b'secure', b'xxxxxx'), (0x3398, b'function', b'xxxxxxxx')):
    assert tree[off:off + len(old)] == old, 'unexpected DeviceTree'
    tree[off:off + len(old)] = new
img[32:32 + n] = aes('-e', DT_KEY, bytes(tree))
write('DeviceTree.n82ap.img3', img)

# 2. Restore ramdisk: system partition size
img = bytearray(read(f'{custom}/018-4443-16.dmg'))
n = struct.unpack('<I', img[28:32])[0]
assert n % 16 == 0
rd = aes('-d', RD_KEY, bytes(img[32:32 + n]))
old = b'<integer>500</integer>'
assert rd.count(old) == 1, 'unexpected ramdisk options'
img[32:32 + n] = aes('-e', RD_KEY, rd.replace(old, b'<integer>%d</integer>' % int(size)))
write('018-4443-16.dmg', img)

# 3. Verbose restore boot, so a hang can be diagnosed from the screen
for name in ('iBSS', 'iBEC'):
    data = read(f'{custom}/{name}.n82ap.RELEASE.dfu')
    assert data.count(VERBOSE_OLD) == 1, f'unexpected {name}'
    write(f'{name}.n82ap.RELEASE.dfu', data.replace(VERBOSE_OLD, VERBOSE_NEW))
print('DeviceTree, ramdisk, iBSS and iBEC ready')
