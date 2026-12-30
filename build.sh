#!/bin/bash
# Build a hacktivated iPhone OS 2.2.1 IPSW for the iPhone 3G from Apple's original one.
# usage: ./build.sh /path/to/iPhone1,2_2.2.1_5H11_Restore.ipsw /path/to/Legacy-iOS-Kit
set -euo pipefail
[ $# = 2 ] || { sed -n 2,3p "$0"; exit 1; }
[ "$(uname)" = Darwin ] || { echo "macOS only"; exit 1; }
STOCK=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); KIT=$(cd "$2" && pwd); cd "$(dirname "$0")"; ROOT=$PWD
T=$ROOT/tools; B=$ROOT/build; OUT=$ROOT/out; BIN=$KIT/bin/macos; PY=/usr/bin/python3
XPWN_COMMIT=20c32e5c12d1b22a9d55a59a0ff6267f539b77f4
ROOTFS_KEY=ee4eeeb62240c1378c739696dff9fef2c88834e98877f55a29c147e7d5b137967197392a
NAME=iPhone1,2_2.2.1_5H11; FW=Firmware/all_flash/all_flash.n82ap.production; KC=kernelcache.release.s5l8900x
step(){ printf '\n== %s\n' "$*"; }
for x in ipsw dmg irecovery idevicerestore; do [ -x "$BIN/$x" ] || { echo "missing $BIN/$x: is that a Legacy iOS Kit folder?"; exit 1; }; done
brew --prefix libusb >/dev/null 2>&1 || { echo "libusb is needed: brew install libusb"; exit 1; }
[ ! -e "$B" ] || { echo "$B already exists: move it away or delete it first"; exit 1; }
step "Checking Apple's IPSW"
echo "e0098e6fab5c90b59e067e03ae3ccd4a7cd0f39c  $STOCK" | shasum -c
mkdir -p "$B"/{bundle,stock,custom,fixed,ma,mb,zip/$FW,zip/Firmware/dfu} "$OUT"
cleanup(){ for m in "$B/ma" "$B/mb"; do mount | grep -qF " on $m " && hdiutil detach "$m" >/dev/null || true; done; }; trap cleanup EXIT

step "Downloading xpwn's 2.2.1 patches"
while read -r _ f; do curl -fsSL -o "$B/bundle/$f" "https://raw.githubusercontent.com/planetbeing/xpwn/$XPWN_COMMIT/ipsw-patch/FirmwareBundles/iPhone1%2C2_2.2.1_5H11.bundle/$f"; done < "$T/xpwn-bundle.sha1"
(cd "$B/bundle" && shasum -c "$T/xpwn-bundle.sha1" >/dev/null)

step "Patching the kernel"
clang -O2 -w -o "$B/lzss" "$T/lzss.c"
unzip -oqj "$STOCK" $KC 018-4451-16.dmg "$FW/DeviceTree.n82ap.img3" -d "$B/stock"
$PY -I "$T/kernel.py" d "$B/stock/$KC" "$B/kc.comp"; "$B/lzss" d "$B/kc.comp" "$B/kc.raw"
/usr/bin/bspatch "$B/kc.raw" "$B/kc.patched" "$B/bundle/kernelcache.release.patch"
"$B/lzss" c "$B/kc.patched" "$B/kc.new"; $PY -I "$T/kernel.py" e "$B/stock/$KC" "$B/kc.new" "$B/$KC"
$PY -I "$T/kernel.py" d "$B/$KC" "$B/v.comp"; "$B/lzss" d "$B/v.comp" "$B/v.raw"; cmp "$B/v.raw" "$B/kc.patched"

step "Building the base IPSW with xpwn"
cp "$STOCK" "$B/kp.ipsw"; (cd "$B"; zip -q kp.ipsw $KC)
FB=$B/FirmwareBundles/$NAME.bundle; mkdir -p "$FB"; cp "$B"/bundle/* "$FB/"
/usr/libexec/PlistBuddy -c "Delete :FirmwarePatches:KernelCache" -c "Set :SHA1 $(shasum "$B/kp.ipsw" | cut -d' ' -f1)" -c "Set :Filename kp.ipsw" "$FB/Info.plist"
(cd "$B"; "$BIN/ipsw" kp.ipsw base.ipsw -ramdiskgrow 10 > ipsw.log 2>&1) || true
[ -s "$B/base.ipsw" ] && unzip -tq "$B/base.ipsw" || { tail "$B/ipsw.log"; exit 1; }
unzip -oqj "$B/base.ipsw" 018-4451-16.dmg 018-4443-16.dmg 'Firmware/dfu/iB*.n82ap.RELEASE.dfu' Firmware/dfu/WTF.s5l8900xall.RELEASE.dfu -d "$B/custom"

step "Fixing DeviceTree, ramdisk, iBSS and iBEC"
$PY -I "$T/fix_images.py" "$B/stock" "$B/custom" "$B/fixed" 560

step "Rebuilding the system image on top of Apple's"
"$BIN/dmg" extract "$B/stock/018-4451-16.dmg" "$B/raw.dmg" -k $ROOTFS_KEY >/dev/null
hdiutil attach -readonly -nobrowse -mountpoint "$B/ma" "$B/raw.dmg" >/dev/null
hdiutil attach -readonly -nobrowse -mountpoint "$B/mb" "$B/custom/018-4451-16.dmg" >/dev/null
$PY -I "$T/rootfs.py" "$B/stock/018-4451-16.dmg" "$B/raw.dmg" "$B/mb" "$B/ma" $ROOTFS_KEY "$B/fixed/018-4451-16.dmg"
hdiutil verify "$B/fixed/018-4451-16.dmg" >/dev/null 2>&1

step "Packing"
cp "$B/fixed/"018-*.dmg "$B/zip/"; cp "$B/fixed/DeviceTree.n82ap.img3" "$B/zip/$FW/"; cp "$B/fixed/"iB*.dfu "$B/zip/Firmware/dfu/"
cp "$B/base.ipsw" "$OUT/${NAME}_Custom.ipsw"; (cd "$B/zip"; zip -qr "$OUT/${NAME}_Custom.ipsw" . -x '*/'); unzip -tq "$OUT/${NAME}_Custom.ipsw"
cp "$B/custom/WTF.s5l8900xall.RELEASE.dfu" "$OUT/WTF.pwned.dfu"
$PY -I "$T/patch_idevicerestore.py" "$BIN/idevicerestore" "$OUT/idevicerestore"; chmod +x "$OUT/idevicerestore"; codesign -f -s - "$OUT/idevicerestore" 2>/dev/null
cp "$BIN/irecovery" "$OUT/irecovery"; ln -sfn "$BIN/lib" "$OUT/lib"
L=$(brew --prefix libusb); clang -w "$T/usbcfg.c" -I"$L/include" -L"$L/lib" -lusb-1.0 -o "$OUT/usbcfg"
(cd "$OUT"; shasum "${NAME}_Custom.ipsw" WTF.pwned.dfu > SHA1SUMS)
echo; echo "Done: $OUT/${NAME}_Custom.ipsw"; echo "Next: ./install.sh   (you can delete $B)"
