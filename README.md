# Pandory1200 AutoNet

Power on THEA1200 and get to Workbench with networking, without having to launch Pandory Services and select **Start Workbench** by hand each time. This unofficial add-on for Pandory1200 lives on your USB stick. It leaves the console firmware untouched.

**Pandory1200 1.1 preview (2027-01-01):** Use [the 1.1 test ZIP](https://github.com/miklesz/Pandory1200-AutoNet/releases/download/v0.1.0-rc.2/Pandory1200-AutoNet-1.1-test.zip) and its included instructions. The original RC2 ZIP is for 1.0. Preparation and menu automation were checked offline on macOS with Amiberry. Full hardware validation of the 1.1 preview is pending. The separate direct-boot prototype is not included. Do not mix 1.0 and 1.1 files.

**[Download RC2](https://github.com/miklesz/Pandory1200-AutoNet/releases/tag/v0.1.0-rc.2)** · [Installation](#prepare-and-install) · [Verification and rollback](#verify-and-recover)

https://github.com/user-attachments/assets/97ffd493-210e-4a94-8b41-16bbd504a0e1

*This 17-second animation replays the boot logs of an earlier prototype on my THEA1200. The first successful DNS lookup came about 39 seconds after Linux started. That setup used a LogiLink WL0237 with an adapter-specific optimisation omitted from RC2. Your boot time will vary.*

## How it works

1. **Before the desktop loads**, an AmigaOS script checks for an IPv4 route. If a route already exists, startup continues as usual. Otherwise the script starts Pandory Services. A marker prevents an immediate restart loop.
2. **The stock Options menu appears.** The helper checks whether the launcher has the keyboard open again. It sends ↑ once to wrap from the first item, Workbench settings, to the last, Start Workbench. It cannot see the selection, so you confirm it yourself on the first run. You can then enable automatic Return.
3. **Workbench starts** and a background check logs the IPv4 route and a DNS lookup. You can read the result in AmigaShell. No manual network test is needed.

## What has been tested?

The prototype ran on a physical THEA1200. I tested the RC2 preparation tool on macOS with Amiberry and simulated the menu and keyboard events. **A fresh RC2 installation still needs an end-to-end hardware test.** Linux support is experimental.

If you try it, please [open an issue](https://github.com/miklesz/Pandory1200-AutoNet/issues) with your THEA1200 firmware version, network adapter, preparation OS and what happened at the Options menu. Keep your credentials, ROM and disk images private.

## Before you start

Use a spare copy of the drive. Boot Workbench directly on power-up. Configure networking in Pandory first. Run **Activate Pandory Services** manually and confirm that the network works. Services may also start SSH. Use a trusted network.

At the stock Options screen, make sure **Workbench settings** is highlighted. Press **Up** once. If **Start Workbench** is highlighted, press **Return**. If your menu behaves differently, stop here.

You'll need the original USB files from the matching Pandory1200 distribution, a working stock THEA1200 Workbench system VHD and UAE settings, your own 512 KiB A1200 Kickstart 3.1 ROM, Python 3.10+, 7-Zip (7zz) and a native Amiberry executable with SDL dummy video support. Use only your own trusted system files. Quit Amiberry. On a Mac with Homebrew, install missing command-line tools with `brew install python sevenzip`.

On Linux, install Python 3.10+ with lzma, a POSIX shell, 7-Zip with the `7zz` command and Amiberry. Check `command -v 7zz amiberry`. If Amiberry is outside PATH, run `export AMIBERRY="/absolute/path/to/amiberry"`. On macOS the tool also checks /Applications/Amiberry.app. Replace /Volumes/THEA1200 throughout with the actual USB mount point (for example /media/alex/THEA1200). File names are case-sensitive on Linux. Avoid commas and colons in paths.

## Prepare and install

1. Unzip the release. Open Terminal in the extracted folder. Adjust the drive and ROM paths below. The output folder must not exist.

   ```sh
   python3 prepare.py "/Volumes/THEA1200" "$HOME/Amiga/kick40068_A1200.rom" "$HOME/AutoNet-build"
   ```

2. Wait for **Verified**. The tool works on local copies and opens Amiberry in the background. If it stops, do not install partial files. Use a fresh output directory to retry. Keep Backup on your computer.
3. In a file manager, show hidden files (Ctrl+H on many Linux desktops, Command+Shift+period in Finder) and open `/Volumes/THEA1200/Pandory/.fs`. Copy only `Ready/pandory.sqxz` here, replacing the old image.
4. Copy `thea1200_system.vhd`, `thea1200_system.uae` and `StartWB.txt` from Ready to the USB root. Replace the two existing system files. Do not copy the whole Ready folder. Eject safely.
5. Boot with the adapter attached. Leave the keyboard alone. In **select** mode AutoNet should move the highlight to **Start Workbench**. Press Return yourself. If focus lands elsewhere, leave automatic confirmation disabled.
6. If selection worked, shut down safely, reconnect the stick to your computer and run the following to enable automatic Return on the next boot.

   ```sh
   echo start > "/Volumes/THEA1200/StartWB.txt"
   ```

The Options screen still appears briefly. The helper checks whether the launcher has the keyboard open. It cannot see the highlighted item. If the check times out, select Start Workbench manually. Do not use the keyboard during the automatic sequence.

## Verify and recover

In AmigaShell run `Type SYS:PNet29/Result` after startup. Look for `lookup OK`. This checks IPv4 routing and DNS. It does not measure radio strength. The USB root contains StartWB.log with the key events. If interrupted after launching Services, a Back16 marker skips the next attempt to avoid a loop. The late script clears it.

To pause both parts, run `Echo off >SYS:PNet29/Off` in AmigaShell and remove StartWB.txt on the computer. To undo the installation, power off, restore the three files from Backup to their original locations and remove StartWB.txt and StartWB.log. Restoring the VHD also rolls back later system changes. Preserve any new work before restoring. Recheck compatibility after any update. Never reuse a patched image on another release.

## Scope

The tool checks the original Pandory image and Services HDF by SHA-256. It extracts the launcher locally and inserts a pre-LoadWB route check and a post-LoadWB diagnostic. Custom startup sequences, prior installs and other Pandory builds are outside the tested setup. Keep the entire build directory private. It contains your system and may include personal settings.

## Developer checks

From the source folder run `python3 test.py "$HOME/AutoNet-build/Ready/pandory.sqxz"` after preparation. These are simulated launcher and keyboard events. They cannot validate how your physical menu reacts. The included 68k Probe was built from net.s. It uses a UDP route check and looks up retrogames.biz without sending an HTTP request.
