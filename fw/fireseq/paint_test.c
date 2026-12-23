/* PAINT mode's rules (paint.c, THE code main.c runs), on the host.
 *   gcc -O2 -Wall -Wextra -I. -fsanitize=bounds -fsanitize-undefined-trap-on-error paint_test.c paint.c -o pt && ./pt */
#include <stdio.h>
#include <string.h>
#include "paint.h"

static int fails, checks;
#define EXPECTED 18
#define CHECK(c, ...) do { checks++; if (!(c)) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); fails++; } } while (0)

int main(void)
{
    uint8_t cv[PAINT_LEN];
    memset(cv, 0, sizeof cv);
    /* the canvas: 4 bits + 1 a pad, neighbours untouched */
    int ok = 1;
    for (int pad = 0; pad < PAINT_PADS; pad++) if (paint_get(cv, pad) != PAINT_BLACK) ok = 0;
    CHECK(ok, "a zeroed canvas is black");
    ok = 1;
    for (int pad = 0; pad < PAINT_PADS; pad++) paint_set(cv, pad, (pad * 7 + 3) % 17 - 1);
    for (int pad = 0; pad < PAINT_PADS; pad++) if (paint_get(cv, pad) != (pad * 7 + 3) % 17 - 1) ok = 0;
    CHECK(ok, "every pad keeps its own colour: all 16 (red = 0 too) and black");
    CHECK(sizeof cv == 40 && PAINT_LEN == 40 && PAINT_LEN_V37 == 32, "a painting is 40 bytes (was 32)");
    memset(cv, 0, sizeof cv);
    paint_set(cv, 5, 9);
    CHECK(cv[2] == 0x90 && cv[32] == 0x20 && paint_get(cv, 4) == PAINT_BLACK && paint_get(cv, 6) == PAINT_BLACK, "pad 5 = the high nibble of byte 2, its neighbours stay black");
    struct { uint8_t lo[4], cv[PAINT_LEN], hi[4]; } g;   /* guard bytes round a canvas (a pointer hides its end from the sanitizer) */
    memset(&g, 0, sizeof g); memset(g.lo, 0xFF, 4); memset(g.hi, 0xFF, 4);
    paint_set(g.cv, 64, 3); paint_set(g.cv, 65, 3); paint_set(g.cv, -1, 3); paint_set(g.cv, -2, 3);
    int zero = 1; for (int i = 0; i < PAINT_LEN; i++) if (g.cv[i]) zero = 0;
    for (int i = 0; i < 4; i++) if (g.lo[i] != 0xFF || g.hi[i] != 0xFF) zero = 0;
    CHECK(zero && paint_get(g.cv, 64) == PAINT_BLACK && paint_get(g.cv, 65) == PAINT_BLACK && paint_get(g.cv, -1) == PAINT_BLACK && paint_get(g.cv, -2) == PAINT_BLACK,
          "pads off the grid are ignored (nothing written, nothing read past the canvas)");
    paint_set(cv, 5, 2); paint_set(cv, 4, 0x1F);
    CHECK(paint_get(cv, 4) == 0x0F && paint_get(cv, 5) == 2, "a colour past 15 never spills into the next pad");
    /* tap: paint, again = wipe */
    memset(cv, 0, sizeof cv);
    CHECK(paint_tap(cv, 10, 3) == 3 && paint_get(cv, 10) == 3, "a tap paints the picked colour");
    CHECK(paint_tap(cv, 10, 3) == PAINT_BLACK && paint_get(cv, 10) == PAINT_BLACK, "a tap on the same colour wipes it");
    paint_set(cv, 10, 4);
    CHECK(paint_tap(cv, 10, 3) == 3, "a tap on another colour paints over it");
    CHECK(paint_tap(cv, 11, 0) == 0 && paint_get(cv, 11) == 0 && paint_tap(cv, 11, 0) == PAINT_BLACK, "red (colour 0) paints and wipes like the others");
    /* the palette: 2 x 2 blocks, red top left, white bottom right, every colour once */
    int seen[PAINT_COLS] = {0}, blocks = 1;
    for (int pad = 0; pad < PAINT_PADS; pad++) {
        int c = paint_swatch(pad);
        seen[c]++;
        int r = pad / 16, col = pad % 16;
        if (paint_swatch((r ^ 1) * 16 + col) != c || paint_swatch(r * 16 + (col ^ 1)) != c) blocks = 0;
    }
    int each = 1; for (int c = 0; c < PAINT_COLS; c++) if (seen[c] != 4) each = 0;
    CHECK(each && blocks, "16 colours, each a 2 x 2 block");
    CHECK(paint_swatch(0) == 0 && paint_swatch(63) == 15 && paint_swatch(2) == 1 && paint_swatch(32) == 8, "red top left, white bottom right, rows of 8");
    /* a painting from v0.37-v0.50 */
    static const uint8_t WANT[16] = {0, 0, 1, 3, 4, 5, 6, 8, 9, 10, 12, 13, 14, 14, 2, 15};
    uint8_t old[PAINT_LEN_V37], cv2[PAINT_LEN];
    for (int k = 0; k < PAINT_LEN_V37; k++) old[k] = (uint8_t)(((2 * k + 1) % 16) << 4 | (2 * k) % 16);
    memset(cv2, 0xFF, sizeof cv2); paint_convert(old, cv2);
    int conv = 1; for (int pad = 0; pad < PAINT_PADS; pad++) if (paint_get(cv2, pad) != (pad % 16 ? WANT[pad % 16] : PAINT_BLACK)) conv = 0;
    CHECK(conv, "an old painting: each colour becomes the same name in the shared list, black stays black");
    /* the row buttons: tap = load, hold = save once */
    paint_btn_t b; paint_btn_init(&b);
    int s = -1;
    paint_btn(&b, 2, true, 1000, &s);
    CHECK(paint_btn_tick(&b, 1999, &s) == PB_NONE && paint_btn(&b, 2, false, 1500, &s) == PB_LOAD && s == 2, "a short tap loads that slot");
    paint_btn(&b, 1, true, 5000, &s); s = -1;
    int t1 = paint_btn_tick(&b, 5000 + PAINT_HOLD_MS - 1, &s), t2 = paint_btn_tick(&b, 5000 + PAINT_HOLD_MS, &s), s2 = s;
    int t3 = paint_btn_tick(&b, 9000, &s), up = paint_btn(&b, 1, false, 9000, &s);
    CHECK(t1 == PB_NONE && t2 == PB_SAVE && s2 == 1 && t3 == PB_NONE && up == PB_NONE, "a hold saves once, when it reaches 1 s, and its release loads nothing");
    paint_btn(&b, 0, true, 100, &s);
    paint_btn(&b, 3, true, 200, &s);
    int other = paint_btn(&b, 3, false, 300, &s);
    CHECK(other == PB_NONE && paint_btn(&b, 0, false, 400, &s) == PB_LOAD && s == 0, "a second button pressed meanwhile is ignored");
    paint_btn(&b, 3, true, 20000, &s); s = -1;
    CHECK(paint_btn(&b, 3, false, 20000 + PAINT_HOLD_MS + 50, &s) == PB_SAVE && s == 3, "a hold let go before any tick saw it still saves");
    paint_btn_init(&b);
    CHECK(paint_btn(&b, 2, false, 10, &s) == PB_NONE && paint_btn(&b, 4, true, 10, &s) == PB_NONE && b.row == -1,
          "a release with no press, or a button past slot 4, does nothing");
    printf("paint_test: %s (%d checks%s)\n", fails ? "FAILED" : "all passed", checks, checks == EXPECTED ? "" : " -- EXPECTED differs!");
    return (fails || checks != EXPECTED) ? 1 : 0;
}
