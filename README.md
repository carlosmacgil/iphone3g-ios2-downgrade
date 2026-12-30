# iPhone 3G → iPhone OS 2.2.1

Build and install a hacktivated **iPhone OS 2.2.1 (5H11)** on an **iPhone 3G** (`iPhone1,2`) from a modern Mac.

The iPhone 3G does not need SHSH blobs for this: its boot chain can be exploited from WTF mode. The hard part is that the usual tools produce a 2.2.1 IPSW that hangs or fails to restore. These scripts fix that.

> [!WARNING]
> - Installing **erases everything** on the phone. Back it up first.
> - Tested on **one** iPhone 3G (baseband 05.15.04) and one Apple Silicon Mac. Use it at your own risk.
> - The IPSW made by `build.sh` has the same contents as the one running on that phone, but it was installed by hand, step by step, starting from recovery mode. **`install.sh` puts those steps in one script and has not yet been run from start to finish.** Reports are welcome.

## What you get

- iPhone OS 2.2.1, activated without iTunes or a SIM.
- No Cydia, and no carrier unlock. The baseband is not changed. Calls and mobile data have not been tested.

## You need

- A Mac with the Xcode command line tools (`xcode-select --install`) and [Homebrew](https://brew.sh).
- `brew install libusb`
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit), downloaded and unpacked. Only its bundled binaries are used.
- Apple's original `iPhone1,2_2.2.1_5H11_Restore.ipsw`, SHA-1 `e0098e6fab5c90b59e067e03ae3ccd4a7cd0f39c`. It is not included here.
- About 3 GB of free space and a cable that works well.

## Use

```bash
./build.sh /path/to/iPhone1,2_2.2.1_5H11_Restore.ipsw /path/to/Legacy-iOS-Kit
```

It takes about 2 minutes and writes everything to `out/`. Then:

```bash
./install.sh
```

It asks you to type `ERASE` and then to put the phone in WTF mode:

1. Turn the phone off and wait for a black screen, with the cable plugged in.
2. Hold **Power + Home** for 10 seconds.
3. Release **Power** and keep holding **Home** for 15 more seconds.

The screen stays black. The script does the rest in about 5 minutes. The phone shows white text while it restores; that is intentional.

If something fails, the phone usually ends up in recovery mode (cable and iTunes logo). You can run `install.sh` again from WTF mode or restore another version with Legacy iOS Kit.

## What was broken, and the fixes

| Symptom | Cause | Fix |
| --- | --- | --- |
| Kernel hangs right after printing `iBoot version` | The DeviceTree size is not a multiple of 16. Apple leaves the last partial AES block in plain text; xpwn's `ipsw` does not, which corrupts the last property | Patch Apple's file directly and leave that block alone (`tools/fix_images.py`) |
| The phone boots the ramdisk but the Mac never sees it | In 2.2.1 restore mode the phone stays in USB configuration 1, which macOS `usbmuxd` ignores | Select the configuration that has the mux interface (`tools/usbcfg.c`) |
| `Unable to receive validation packet`; the device log says `asr did not exit: status = 0xb` | The 2.2.1 `asr` crashes on the system image rebuilt by `ipsw` | Keep Apple's image and rewrite only the 25 chunks (of 1767) that hold the 4 patched files (`tools/rootfs.py`) |

The exact reason `asr` crashes was not traced; keeping Apple's layout avoids it.

## Credits

- [xpwn](https://github.com/planetbeing/xpwn) by planetbeing: the 2.2.1 patches (downloaded by `build.sh` from a fixed commit) and the `ipsw` and `dmg` tools.
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) by LukeZGD: the macOS binaries.
- [libimobiledevice](https://libimobiledevice.org): `idevicerestore` and `irecovery`.
- Haruhiko Okumura: the LZSS algorithm used in `tools/lzss.c`.

These scripts were written with the help of Claude.

## License

GPLv3, see [LICENSE](LICENSE). This repository contains no Apple software. Not affiliated with Apple.
