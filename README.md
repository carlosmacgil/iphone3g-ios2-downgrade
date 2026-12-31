# iPhone 3G → iPhone OS 2.0 or 2.2.1

Build and install **iPhone OS 2.0 (5A347)** or **2.2.1 (5H11)** on an **iPhone 3G** (`iPhone1,2`) from a modern Mac.

The iPhone 3G does not need SHSH blobs for this: its boot chain can be exploited from WTF mode. The hard part is that the usual tools produce a 2.x IPSW that hangs or fails to restore. These scripts fix that.

> [!WARNING]
> - Installing **erases everything** on the phone. Back it up first.
> - Tested on **one** iPhone 3G (baseband 05.15.04) and one Apple Silicon Mac. Use it at your own risk.
> - Both versions have booted and shown as activated on that phone, using IPSWs with the same contents as the ones `build.sh` makes. They were installed by hand, step by step. **`install.sh` puts those steps in one script and has not yet been run from start to finish.** Reports are welcome.
> - In one of the 2.0 installs, USB dropped while the phone was writing its boot files. The phone finished on its own and booted. If you see `Could not read data (-256)` after `Flashing firmware`, wait a few minutes before touching it.

## What you get

- iPhone OS 2.0 or 2.2.1, activated without iTunes or a SIM. With `--no-hacktivate` the phone stops at the "Connect to iTunes" screen; activating it with Apple has not been tested.
- No Cydia, and no carrier unlock. The baseband is not changed. Calls and mobile data have not been tested.

## You need

- A Mac with the Xcode command line tools (`xcode-select --install`) and [Homebrew](https://brew.sh).
- `brew install libusb`
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit), downloaded and unpacked. Only its bundled binaries are used.
- Apple's original IPSW, which is not included here:

  | Version | File | SHA-1 |
  | --- | --- | --- |
  | 2.0 | `iPhone1,2_2.0_5A347_Restore.ipsw` | `af9506ca0034e462674f9f59c5406f159eaf9fc1` |
  | 2.2.1 | `iPhone1,2_2.2.1_5H11_Restore.ipsw` | `e0098e6fab5c90b59e067e03ae3ccd4a7cd0f39c` |
- About 3 GB of free space and a cable that works well.

## Use

```bash
./build.sh /path/to/iPhone1,2_2.0_5A347_Restore.ipsw /path/to/Legacy-iOS-Kit
```

The version is recognised from the file. It takes about 2 minutes and writes everything to `out/<version>/`. Then, with no other iPhone, iPod or iPad plugged in:

```bash
./install.sh 2.0
```

It asks you to type `ERASE` and then to put the phone in WTF mode:

1. Turn the phone off and wait for a black screen, with the cable plugged in.
2. Hold **Power + Home** for 10 seconds.
3. Release **Power** and keep holding **Home** for 15 more seconds.

The screen stays black. The script does the rest in 5 to 10 minutes. The phone shows white text while it restores; that is intentional.

If something fails, the phone usually ends up in recovery mode (cable and iTunes logo). You can run `install.sh` again from WTF mode or restore another version with Legacy iOS Kit.

## What was broken, and the fixes

| Symptom | Cause | Fix |
| --- | --- | --- |
| Kernel hangs right after printing `iBoot version` | The DeviceTree size is not a multiple of 16. Apple leaves the last partial AES block in plain text; xpwn's `ipsw` does not, which corrupts the last property | Patch Apple's file directly and leave that block alone (`tools/fix_images.py`) |
| 2.0 only: the phone goes back to recovery, and its console says `size mismatch from lzss` | iBoot 2.0 refuses a kernel whose compressed size is not exactly Apple's | Recompress it to the same size (`tools/lzss.c`) |
| The phone boots the ramdisk but the Mac never sees it | In 2.x restore mode the phone stays in USB configuration 1, which macOS `usbmuxd` ignores | Select the configuration that has the mux interface (`tools/usbcfg.c`) |
| `Unable to receive validation packet`; the device log says `asr did not exit: status = 0xb` | The 2.x `asr` crashes (seen on 2.2.1) on the system image rebuilt by `ipsw` | Keep Apple's image and rewrite only the chunks (about 25 of 1760) that hold the 4 patched files (`tools/rootfs.py`) |

The exact reason `asr` crashes was not traced; keeping Apple's layout avoids it.

## Credits

- [xpwn](https://github.com/planetbeing/xpwn) by planetbeing: the 2.0 and 2.2.1 patches (downloaded by `build.sh` from a fixed commit) and the `ipsw` and `dmg` tools.
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) by LukeZGD: the macOS binaries.
- [libimobiledevice](https://libimobiledevice.org): `idevicerestore` and `irecovery`.
- Haruhiko Okumura: the LZSS algorithm used in `tools/lzss.c`.

These scripts were written with the help of Claude.

## License

GPLv3, see [LICENSE](LICENSE). This repository contains no Apple software. Not affiliated with Apple.
