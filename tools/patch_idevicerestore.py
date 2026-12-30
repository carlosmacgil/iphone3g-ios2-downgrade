#!/usr/bin/env python3
"""Make a copy of idevicerestore that boots the ramdisk with -v instead of -progress. usage: in out"""
import sys
old = b'rd=md0 nand-enable-reformat=1 -progress\0'
data = open(sys.argv[1], 'rb').read()
assert old in data, 'boot-args not found: use the idevicerestore bundled with Legacy iOS Kit'
open(sys.argv[2], 'wb').write(data.replace(old, old.replace(b'-progress', b'-v       ')))
