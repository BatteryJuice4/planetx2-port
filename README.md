# Planet X2 for PC (Breadbin-6502)

Play the Commodore 64 real-time strategy game **Planet X2** like a native PC game:
start it, pick your disk image once, play. It runs on Breadbin-6502
(`external/breadbin-6502`), a small C64 launcher with an embedded emulator, built here
with a Planet X2 game pack: the game's window title and icon, its controls ready to go
(keyboard and gamepad), no LOAD/RUN typing, and a check that your disk is a known good one.

**The game itself is not included.** You need your own copy of the Planet X2 disk image
(`.d64`). It's only ever read, never changed or uploaded.

## What you need

Planet X2 runs on a real 1541 disk drive and Commodore's own system ROMs, so besides the
disk image you need your own dumps of:

- the C64 **KERNAL** and **BASIC** ROMs, named `kernal.rom` and `basic.rom` (8 KB each);
  `chargen.rom` (4 KB) is optional;
- the **1541 drive** ROM, named `1541.rom` (16 KB), or `1541-c000.rom` and
  `1541-e000.rom` (8 KB each).

Put them in the system ROM folder:

| OS | Folder |
|---|---|
| Linux / BSD | `~/.config/breadbin-6502/roms/system/` (or `$XDG_CONFIG_HOME/...`) |
| Windows | `%APPDATA%\breadbin-6502\roms\system\` |
| macOS | `~/Library/Application Support/breadbin-6502/roms/system/` |

Why: the game calls code inside the original KERNAL, so the free Open ROMs the launcher
normally uses can't run it, and each map is a file read through the disk drive. If a ROM
is missing, the launcher says which one and where to put it.

## Playing

1. Start `planet-x2`.
2. Click **Select ROM…** (or drag your `.d64` onto the window) and pick your disk image.
3. Play. Next time, the game starts straight away. Starting a map takes about half a
   minute, as on the real machine (the game unpacks it).

The game is played on the keyboard; the game's manual has the full list.

| Key | Gamepad | Action |
|---|---|---|
| Arrow keys (or W A S D) | d-pad or left stick | move |
| Enter | A | browse the map / select |
| `` ` `` (left of 1) | B | cancel (the C64's ← key) |
| Space | X | fire (tank) |
| F1 – F8 | Y = F1, L-stick click = F2, LT = F3, R-stick click = F4, RT = F5, Back = F7 | options shown on the right; F1 starts a game on the title screen |
| 0 – 9 | | select a unit |
| + / − | RB / LB | next / previous building |
| M | | music on/off |
| End | | pause (the C64's RUN/STOP) |
| Esc | Start | open the launcher menu (also pauses) |
| F11 | | fullscreen |

F6 and the unit number keys are keyboard-only. Gamepad buttons can be changed in your
settings file (`[input.c64_keys]`).

The rest of the C64 keyboard works too: keys stay pressed while you hold them, Tab or
Left Ctrl is the C64's CTRL and Left Alt its Commodore key. By default your keys type what
is printed on them (Shift+2 gives `@` on a US keyboard). If you'd rather have keys where
they sit on a real C64, choose **Keyboard: C64 layout** on the menu's Input tab.

Known good disk:

| File | SHA-1 of the disk data |
|---|---|
| `Planet-X2.D64` | `d904c82735a2763be5d11999fe6ccaf20669b3f0` |

Other copies can still be played. The launcher warns you first.

Settings are stored in `~/.config/breadbin-6502/games/planet-x2/` (Linux/BSD),
`%APPDATA%\breadbin-6502\games\planet-x2\` (Windows) or
`~/Library/Application Support/breadbin-6502/games/planet-x2/` (macOS). If the game
writes to its disk, the written disk is kept there too (`disks/`); your own file is never
changed.

## Building

```sh
git clone --recursive <this repo>
cd planetx2-port
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build      # checks the game pack, no game files needed
./build/planet-x2
```

Release packages (`planetx2-port-<version>-<os>-<arch>`: a `.tar.gz` on Linux, a `.zip`
on Windows/macOS, plus a Linux AppImage). They contain no game or ROM files:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DPLANETX2_BUILD_TESTS=OFF -DBB_SOURCE_URL=https://…
cmake --build build --config Release
(cd build && cpack -C Release)
external/breadbin-6502/packaging/linux/make-appimage.sh build   # needs appimagetool
```

CI builds them for version tags.

### Recompiled build (optional, for yourself only)

The launcher can run the game's 6502 code as C compiled into the executable instead of
emulating the CPU. It plays the same (replays match frame for frame); the gain is small
because most of the time goes to the emulated chips. Planet X2 is loaded from disk, so
there's no ROM to translate: first record which code your copy runs, then build from that
map:

1. In the game, open the menu (Esc), tick **Record code** on the ROM tab and play. The
   map is kept in your config folder (`coverage/d904c827….bbcov`, next to `games/`) and
   grows every session; it's saved every few minutes and when you quit.
2. Build:

   ```sh
   cmake -S . -B build-recomp -DCMAKE_BUILD_TYPE=Release -DPLANETX2_RECOMP=ON
   cmake --build build-recomp
   ./build-recomp/planet-x2
   ```

   The build finds the map by itself (or pass `-DPLANETX2_COVERAGE=/path/to/map.bbcov`).
   After playing more, `cmake --build build-recomp` again regenerates from the bigger map.

Without playing, random input can make a first map:
`./build/planet-x2 --headless --frames 30000 --random-input 1 --coverage DIR`.

Code the map never saw is still emulated, so a bigger map only means more of it is
compiled. Next to the map, `….txt` says what the last session ran and, in a recompiled
build, which code still had to be emulated (it's in the map now: rebuild to compile it). The recompiled code is used only with the disk the map came from (switch it off
with the "Recompiled code" box on the ROM tab, or `--core interp`). Such a build contains
code derived from your copy of the game: don't share it (it has no packaging targets).

If you cloned without `--recursive`, run `git submodule update --init --recursive`.
Build requirements are the launcher's (see `external/breadbin-6502/README.md`): CMake ≥ 3.20,
a C11/C++17 compiler, and on Linux the X11, OpenGL, PulseAudio and D-Bus development
packages.

## Layout

```
gamepacks/planet-x2/  game pack: game.toml, icon.png, banner.png (built into the executable)
external/breadbin-6502/   the launcher, a git submodule pinned to a release tag
external/breadbin-recomp/ the recompiler (only used by PLANETX2_RECOMP), pinned the same way
tools/make_art.py     generates icon.png and banner.png (original, procedural art)
tests/                game pack checks
```

The launcher version is pinned on purpose: updating it is a deliberate step
(`git -C external/breadbin-6502 checkout vX.Y.Z`, test, commit). The build refuses a
launcher older than `min_launcher_version` in `game.toml`.

## License

This repository is licensed under the **GNU Affero General Public License v3.0**
(see `LICENSE`), like Breadbin-6502. The artwork in `gamepacks/planet-x2/` is original
and generated by `tools/make_art.py`; it contains nothing from the original game.
Planet X2 is a game by David Murray (The 8-Bit Guy); this project isn't affiliated with
or endorsed by its makers. Please buy the game from them.
