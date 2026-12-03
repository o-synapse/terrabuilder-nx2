# Terraria2NX2

Build your own copy of Terraria (PC, 1.4.5.8) into a homebrew `.nro` for the
**Nintendo Switch 2**, launched from hbmenu under
[kaiHEN](https://github.com/ouncebrew/kaihen).

This repository contains **no game files and no game builds**. It is a set of
scripts and patches that re-target
[terrabuilder-nx](https://github.com/JohnUzoka/terrabuilder-nx) (a Switch 1
port pipeline: Mono AOT + FNA) to the Switch 2 using
[ounce-devkit](https://github.com/ouncebrew/ounce-devkit). You supply your own
legally purchased copy of Terraria; the result is for your own console only.
Do not share the `.nro` you build: it contains the game.

> Unofficial fan project. Not affiliated with or endorsed by Re-Logic, Nintendo,
> Valve, or the authors of the projects it builds on.

<img width="1262" height="932" alt="image" src="https://github.com/user-attachments/assets/d913b66d-a976-42f8-896c-9cf815eeb8de" />


## Status

| | |
| --- | --- |
| Boots and plays on Switch 2 (kaiHEN) | Yes |
| Controller input, audio | Yes |
| Chat with a controller (system keyboard) | Yes |
| Frame rate | 60 fps normally; **known issue**: can drop to 15 fps after dying or opening the map, until restart (being investigated) |
| Multiplayer | Works, can join vanilla and TShock servers, plays well |
| Steam features (friends, Steam invites, cloud) | Not available (Steam cannot run on the Switch; see below) |
| Terraria 1.4.6.x | Not yet (the IL patches target 1.4.5.8) |

## How it works

terrabuilder-nx turns Terraria's managed code into native ARM64 code with Mono
AOT, packs the game into the NRO's RomFS, and links a launcher with Mono, FNA3D
(OpenGL), FAudio and SDL2. Its output targets the Switch 1 (libnx and the Switch 1
Mesa/Nouveau GPU driver), which does not run on the Switch 2.

This project changes what is Switch 1-specific:

- **System library:** libounce (libnx-compatible, for Switch 2) instead of libnx,
  with Switch 2 CPU flags (Cortex-A78C).
- **GPU:** OunceVK (Mesa NVK for the Switch 2 GPU) with OpenGL through Zink,
  instead of the Switch 1 Mesa/Nouveau stack. EGL uses the default `NWindow`, so
  SDL2 and FNA3D's OpenGL path work unchanged.
- **Steam's Linux build:** Steam's `Terraria.exe` differs from GOG's only by
  Steam integration (its `FNA.dll` and embedded `ReLogic.dll` are identical).
  `patches/SteamPatch.cs` makes the game client use no social backend instead of
  starting Steamworks, so both GOG's and Steam's Linux 1.4.5.8 builds work.
- **Controller chat:** clicking both sticks (L3+R3) opens chat; the Switch
  system keyboard opens, and the line is typed and sent when you press OK.
  Other text boxes (names, signs) also use the system keyboard.
- **Diagnostics:** window focus/background events are logged to
  `sd:/mono/log.txt`; debug builds also log GC statistics.

The Mono runtime, ICU, FNA3D, FAudio and SDL2 archives from terrabuilder-nx's
prebuilt toolchain are reused unchanged: they only use newlib and the libnx API,
which libounce keeps.

## Layout

```
README.md
src/switch2-port/
  link-arguments.switch2.json   Switch 2 link line (libounce + OunceVK)
  patches/SteamPatch.cs         Steam build: client social mode Steam -> None
  tools/
    setup_terrabuilder_switch2.sh  makes the patched terrabuilder-nx working copy
    apply_steam_support.py         Steam Linux Terraria.exe support
    apply_chat_support.py          L3+R3 chat + system keyboard in vanilla builds
    apply_diagnostics.py           focus-event logging, GC stats in debug builds
    tb.sh                          runs the working copy's CLI
    monitored_build.sh             build with memory cap, swap and crash-safe logs
    fetch_image.py                 download a container image on the host
    make_rootfs.sh, rootfs_run.sh  use that image as a chroot
    podman-chroot.py               `podman` stand-in that runs builds in the chroot
    setup_ounce_devkit.sh          install ounce-devkit into the chroot
    build_gles_test.sh             build ounce-devkit's GLES triangle test NRO
    inspect/                       small Mono.Cecil tool to inspect Terraria.exe
```

The upstream projects are cloned next to `switch2-port/` in `src/` and are not
part of this repository.

## Requirements

- A Nintendo Switch 2 running kaiHEN (firmware 23.0.1) with hbmenu working.
- Your own copy of **Terraria 1.4.5.8 for Linux**: either GOG's Linux build, or
  Steam's Linux depot. Steam's Windows build (XNA) cannot be used. With your
  Steam account, in the Steam console:
  `download_depot 105600 105602 4206021387845829879` (1.4.5.8, 23 August 2026).
- A Linux environment (developed on WSL2 Ubuntu 24.04 on Windows), run as root,
  with Python 3, git, rsync, curl and systemd.
- About 10 GB of free disk space.

## Building

The pipeline was developed on a machine where the WSL VM crashed whenever
podman or Docker unpacked images, so builds run in a **chroot** made from
devkitPro's image instead of a container. On a machine where podman works, the
original terrabuilder-nx container flow should work with the same patches, but
that has not been tested.

1. **Clone the sources** into `src/` (commits this was built and tested with):

   | Repository | Commit |
   | --- | --- |
   | https://github.com/JohnUzoka/terrabuilder-nx | `2ecd862560b6` |
   | https://github.com/ouncebrew/ounce-devkit | `707bcc9f2ce4` |

   Package versions installed by ounce-devkit: libounce 20261127, ouncevk
   20261123.1, libkaihen 20261201.1.

2. **Make the build root** (`/opt/tb/ounce-devkit`): download devkitPro's
   `devkitpro/devkita64:20260219` image, unpack it, and install the Switch 2
   devkit into it. `setup_ounce_devkit.sh` adds the `[ounce]` pacman repository
   and trusts its signing key (fingerprint
   `DFEAE7FA965D1E6C0D41D4D75DB9FDBFA4A4DE29`).

   ```sh
   python3 src/switch2-port/tools/fetch_image.py devkitpro/devkita64:20260219 /tmp/img/devkita64.tar
   sudo bash src/switch2-port/tools/make_rootfs.sh /tmp/img/devkita64.tar /opt/tb/ounce-devkit
   sudo bash src/switch2-port/tools/rootfs_run.sh /opt/tb/ounce-devkit \
       -v "$PWD/src/ounce-devkit:/ounce-devkit:ro" -v "$PWD/src/switch2-port/tools:/tools:ro" \
       -- bash /tools/setup_ounce_devkit.sh
   ```

3. **Make the patched terrabuilder-nx working copy** (`/opt/tb/terrabuilder`)
   and install the `podman` stand-in (`/opt/tb/bin/podman`):

   ```sh
   sudo bash src/switch2-port/tools/setup_terrabuilder_switch2.sh
   ```

4. **Install terrabuilder-nx's prebuilt toolchain** (downloaded and checked
   against its pinned SHA-256):

   ```sh
   sudo bash src/switch2-port/tools/tb.sh toolchain --bundle
   ```

5. **Build**, with your game folder (on the Linux filesystem for speed):

   ```sh
   sudo bash src/switch2-port/tools/monitored_build.sh /tmp/tb-logs \
       build --target vanilla --game-dir /path/to/Terraria-1.4.5.8 --out /opt/tb/out
   ```

   Add `--profile debug` for a diagnostic build (`Terraria-debug.nro`). The first
   build takes about 30–40 minutes, mostly AOT compilation; later builds reuse
   cached stages.

   `monitored_build.sh` caps the build's memory with a cgroup
   (`TB_MEMORY_MAX`, default `2G`) and uses `/swapfile` if it exists. On Windows,
   if WSL crashes during builds, check that Windows has a page file: without
   one, the WSL VM is killed when it grows faster than Windows can commit
   memory. Capping WSL in `%UserProfile%\.wslconfig` (`memory=2GB`,
   `swap=16GB`) also works.

The output is in `/opt/tb/out/Terraria/sdcard/`.

### Hardware check (optional)

Before building Terraria, `build_gles_test.sh` builds ounce-devkit's GLES
triangle example; if it runs from hbmenu, libounce and OunceVK work on your
console.

## Installing

Copy the contents of `sdcard/` to the root of the SD card:

```
sd:/switch/Terraria.nro
sd:/mono/config.ini
sd:/mono/etc/icudt77l.dat
```

Start kaiHEN, open hbmenu (hold R while launching a Switch 2 game), and start
Terraria. Saves and settings are kept in `sd:/switch/terraria/`.

## Controls and tips

- **L3+R3** (click both sticks): open chat. Type in the system keyboard and
  press OK to send; B cancels.
- **Plus+Minus**: show or hide the frame-rate counter.
- **Resolution:** use 1920x1080 (the Switch 2's screen resolution) and make
  the interface bigger with *Settings → Interface → UI Scale*. At 1280x720 the
  image is stretched 1.5× and looks blurry.
- Logs go to `sd:/mono/log.txt`.

## Known issues

- **Frame rate drops to 15 fps** after dying or opening the full map, and stays
  there until the game is restarted. Pressing HOME or changing the resolution
  does not fix it. A debug build with timing and GC logs is being used to find
  the cause.
- **Terraria 1.4.6.x** is not supported yet: it switches to SDL3, and the IL
  patches check for 1.4.5.8's exact code.
- Hosting a multiplayer game from the console is not supported (as in
  terrabuilder-nx); joining has not been tested on Switch 2.

## Media
<img width="1253" height="748" alt="image" src="https://github.com/user-attachments/assets/6b3e357a-984e-4a28-a174-cdfd39db213d" />
<img width="1261" height="712" alt="image" src="https://github.com/user-attachments/assets/3648c81f-816b-4849-bd52-3e56978a84df" />


## Credits and licenses

This project builds on:

- [terrabuilder-nx](https://github.com/JohnUzoka/terrabuilder-nx) by JohnUzoka:
  the whole Switch build pipeline, launcher and Terraria/FNA patches.
- [mono-nx](https://github.com/exelix11/mono-nx) by exelix11 (MIT): Mono on
  Switch homebrew.
- [kaiHEN](https://github.com/ouncebrew/kaihen) (GPL-2.0),
  [libounce](https://github.com/ouncebrew/libounce) (ISC),
  [OunceVK](https://github.com/ouncebrew/ouncevk) (Mesa, MIT) and
  [ounce-devkit](https://github.com/ouncebrew/ounce-devkit) (MIT) by ouncebrew:
  Switch 2 homebrew, the libnx-compatible library and the GPU driver.
- [FNA](https://github.com/FNA-XNA/FNA), FNA3D, FAudio, SDL2, devkitPro and
  libnx. See terrabuilder-nx's `THIRD_PARTY_NOTICES.md` for the full list of
  components linked into the NRO and their licenses.

The scripts in `src/switch2-port/tools/apply_*.py` edit terrabuilder-nx's
source and contain short excerpts of it, as anchors for their edits.
terrabuilder-nx does not state a license for its own code at the commit above.

Terraria is © Re-Logic. Nintendo Switch 2 is a trademark of Nintendo.

Licensing: **MIT**
