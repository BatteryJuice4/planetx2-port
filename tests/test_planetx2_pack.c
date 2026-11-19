// Checks that gamepacks/planet-x2/game.toml parses with the pinned launcher and still
// says what was verified against the real disk.
#include "gamepack/gamepack.h"
#include "input/keynames.h"
#include "core/core.h"
#include "platform/gamepad.h"

#include <stdio.h>
#include <string.h>

#ifndef PLANETX2_PINNED_LAUNCHER
#error "CMake passes the submodule's launcher version"
#endif

static int failures;
#define CHECK(cond, ...) do { if (!(cond)) { fprintf(stderr, "FAIL %s:%d: ", __FILE__, __LINE__); \
    fprintf(stderr, __VA_ARGS__); fputc('\n', stderr); failures++; } } while (0)

int main(int argc, char** argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: test_planetx2_pack path/to/game.toml\n");
        return 2;
    }
    static char text[256 * 1024];
    FILE* f = fopen(argv[1], "rb");
    if (!f) {
        fprintf(stderr, "can't open %s\n", argv[1]);
        return 1;
    }
    size_t n = fread(text, 1, sizeof(text) - 1, f);
    fclose(f);
    text[n] = 0;

    gamepack_t p;
    settings_t d;
    settings_default(&d);
    char err[256], warns[4096];
    CHECK(gamepack_parse(text, n, &p, &d, err, sizeof(err), warns, sizeof(warns)), "parse failed: %s", err);
    CHECK(warns[0] == 0, "unexpected warnings:\n%s", warns);

    CHECK(!strcmp(p.id, "planet-x2") && !strcmp(p.title, "Planet X2"), "id/title");
    CHECK(p.media == GAMEPACK_MEDIA_DISK, "disk game");
    CHECK(gamepack_knows_sha1(&p, "d904c82735a2763be5d11999fe6ccaf20669b3f0"), "verified disk hash missing");
    CHECK(p.needs_original_roms, "needs the original KERNAL (calls $F142)");
    CHECK(p.drive == GAMEPACK_DRIVE_REQUIRED, "maps are SEQ files: the 1541 is required, fast loading allowed");
    // Keyboard game: nothing bound to the joystick, so arrows and space type on the C64.
    for (int a = 0; a < INPUT_ACTION_COUNT; a++) {
        for (int b = 0; b < INPUT_MAX_BINDS; b++) CHECK(d.input.keys[a][b] == 0, "action %d is bound", a);
    }
    CHECK(d.input.pad_c64_key[GAMEPAD_UP] == CORE_KEY_CSRUP && d.input.pad_c64_key[GAMEPAD_LS_DOWN] == CORE_KEY_CSRDOWN &&
          d.input.pad_c64_key[GAMEPAD_LEFT] == CORE_KEY_CSRLEFT && d.input.pad_c64_key[GAMEPAD_LS_RIGHT] == CORE_KEY_CSRRIGHT,
          "d-pad and stick are cursor keys");
    CHECK(d.input.pad_c64_key[GAMEPAD_A] == CORE_KEY_RETURN && d.input.pad_c64_key[GAMEPAD_B] == CORE_KEY_LEFTARROW &&
          d.input.pad_c64_key[GAMEPAD_X] == CORE_KEY_SPACE, "A = Return, B = <- (cancel), X = Space (fire)");
    CHECK(d.input.pad_c64_key[GAMEPAD_Y] == CORE_KEY_F1 && d.input.pad_c64_key[GAMEPAD_LSTICK] == CORE_KEY_F2 &&
          d.input.pad_c64_key[GAMEPAD_LT] == CORE_KEY_F3 && d.input.pad_c64_key[GAMEPAD_RSTICK] == CORE_KEY_F4 &&
          d.input.pad_c64_key[GAMEPAD_RT] == CORE_KEY_F5 && d.input.pad_c64_key[GAMEPAD_BACK] == CORE_KEY_F7, "options F1-F5, F7");
    CHECK(d.input.pad_c64_key[GAMEPAD_LB] == '-' && d.input.pad_c64_key[GAMEPAD_RB] == '+', "LB/RB = -/+ (buildings)");
    CHECK(d.input.pad_c64_key[GAMEPAD_START] == 0 && d.input.pad_c64_key[GAMEPAD_GUIDE] == 0, "Start/Guide open the menu");
    CHECK(p.ntsc, "NTSC");
    CHECK(d.video.crop_border && !strcmp(d.video.palette, "colodore"), "video defaults");
    CHECK(gamepack_launcher_ok(&p, PLANETX2_PINNED_LAUNCHER), "pinned launcher %s too old for the pack", PLANETX2_PINNED_LAUNCHER);
    CHECK(!gamepack_launcher_ok(&p, "0.9.0"), "0.9.0 lacks unbound actions and drive = required; the pack must require 0.10.0");
    if (failures == 0) printf("test_planetx2_pack: all passed\n");
    return failures ? 1 : 0;
}
