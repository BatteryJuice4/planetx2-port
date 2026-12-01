# CLAUDE.md: planetx2-port

Planet X2 game pack + branded build of Breadbin-6502. The full project guide lives in
the workspace `CLAUDE.md` one level up (`../CLAUDE.md`). Read it first, especially:
**Workspace layout**, **Supported media**, **System ROMs**, **Game pack format**,
**ROM handling**, **Testing** and **Working conventions**.

Repo-specific rules:

- **Only Planet X2-specific things live here:** `gamepacks/planet-x2/` (game.toml, art),
  docs, and the branded build. Anything the game needs from the launcher is added to
  `breadbin-6502` as a generic, config-driven option, released, and then adopted here.
- **The launcher is a submodule pinned to a tag** (`external/breadbin-6502`, currently
  `v0.12.0`; breadbin-recomp at `v0.3.0`, used only by `PLANETX2_RECOMP`). Update deliberately: check out the new tag, rebuild, run the game with the
  owner's disk, then commit the submodule bump. Keep `min_launcher_version` in
  `game.toml` honest; CMake refuses older launchers.
- **Names:** game id and executable `planet-x2`, repo `planetx2-port`.
- **Never commit the disk image** or any game media/ROMs (`.gitignore` covers `*.crt
  *.bin *.prg *.d64 *.g64 *.tap *.t64 roms/`), nor the game's manual. Artwork must be
  original: regenerate it with `tools/make_art.py`, don't add the game's art or logo.
- Verified facts (owner's "Planet-X2.D64", Nov 2026): disk-data SHA-1
  `d904c82735a2763be5d11999fe6ccaf20669b3f0`; files PLANET-X2.PRG, CHARSET/MUSIC/SCREENS
  .PRG (plain KERNAL LOADs, fast loading serves them) and GMAP01-10 (SEQ, read with
  OPEN/GET, so the 1541 is required: `[load] drive = "required"`). The main program calls
  `$F142` (inside the original KERNAL's GETIN) and with the Open ROMs the map never loads
  ("Game over" at once), hence `system_roms = "original"`. Played entirely on the keyboard
  (no joystick): all joystick actions are left empty so arrows/Space type on the C64; pads
  get keys through `[input.c64_keys]`. Title: F1 start, F3 map, F5 difficulty; map load
  + unpack takes ~2000 frames. **NTSC** chosen (US game); not yet compared by the owner.
- Recompiled build: `PLANETX2_RECOMP=ON [-DPLANETX2_COVERAGE=<sha1>.bbcov]` (off by
  default; the map defaults to `<config>/coverage/<known sha1>.bbcov`, which the
  launcher's "Record code" setting (0.12.0+) fills while the owner plays, with a
  `<sha1>.txt` code report beside it; or `--coverage DIR`, e.g. headless
  `--random-input 1`; no ROM argument, disk games are generated from the map alone). Verified Dec 2026: an 8000-frame
  interpreter replay matches on `--core recomp` with identical `--checksum`, 98.8% of
  cycles generated (map of 4522 addresses). Never commit maps or `generated/`.
- License: AGPL-3.0, matching the launcher.

Build: `cmake -S . -B build && cmake --build build && ctest --test-dir build`.
The executable is `build/planet-x2`.
