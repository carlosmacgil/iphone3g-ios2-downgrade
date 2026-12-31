#!/bin/bash
# Install the IPSW made by build.sh on an iPhone 3G in WTF mode. ERASES THE PHONE.
# usage: ./install.sh VERSION [--check]    (VERSION: 2.0 or 2.2.1)
V=${1:-}; [ -n "$V" ] || { sed -n 3p "$0"; exit 1; }; shift
cd "$(dirname "$0")/out/$V" 2>/dev/null || { echo "run ./build.sh with the $V IPSW first"; exit 1; }
IPSW=$(ls iPhone1,2_*_Custom.ipsw)
die(){ echo "ERROR: $*"; exit 1; }
say(){ echo "$(date +%T) $*"; }
usb(){ ioreg -p IOUSB -l -w0 | awk -F'= ' '/"idProduct"/{print $2}' | grep -qx "$1"; }  # 4642 WTF, 4647 DFU, 4737 recovery, 4754 normal/restore
waitfor(){ local i=0; until usb "$1"; do i=$((i+1)); [ $i -gt "$2" ] && die "$3"; sleep 0.1; done; }
shasum -c SHA1SUMS >/dev/null 2>&1 || die "files in out/ are missing or changed: run ./build.sh again"
echo "Files OK."; [ "${1:-}" = --check ] && exit 0
echo "This ERASES EVERYTHING on the iPhone 3G. Unplug any other iPhone, iPod or iPad."
read -r -p "Type ERASE to continue: " R; [ "$R" = ERASE ] || die "cancelled"
cat <<'T'

Put the iPhone in WTF mode, plugged in:
  1. Turn it off and wait for a black screen.
  2. Hold Power + Home for 10 seconds.
  3. Release Power only, keep holding Home for 15 more seconds.
The screen stays black. Do not touch the cable afterwards.

T
LOG=restore-$(date +%Y%m%d-%H%M%S).log; W=
trap '[ -n "$W" ] && kill $W 2>/dev/null' EXIT
caffeinate -i -w $$ &
say "waiting for WTF mode"; waitfor 4642 12000 "WTF mode not seen"
say "sending pwned WTF"; ./irecovery -f WTF.pwned.dfu >> "$LOG" 2>&1
waitfor 4647 600 "the iPhone did not enter DFU"; sleep 1
Q=$(./irecovery -q 2>/dev/null)
grep -q 'MODEL: n82ap' <<<"$Q" || die "this is not an iPhone 3G"
grep -qF "SRTG: $(cat IBOOT)" <<<"$Q" || die "the pwned $V WTF is not running"
# In 2.x restore mode the phone stays in USB configuration 1, which macOS ignores: switch it to 3
( for i in $(seq 1 300); do ./usbcfg set 2>/dev/null | grep -q 'current 3' && break; sleep 1; done ) & W=$!
say "restoring, 5 to 10 minutes. Log: out/$V/$LOG"
./idevicerestore -e -y -c -P -d --cache-path cache "$IPSW" >> "$LOG" 2>&1; r=$?
if [ $r = 0 ]; then say "done: the iPhone will boot into $V"; else say "failed (code $r), last lines:"; tr '\r' '\n' < "$LOG" | grep -av '^progress' | tail -8; fi
exit $r
