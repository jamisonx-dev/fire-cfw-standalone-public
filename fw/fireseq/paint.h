/* PAINT mode (v0.37): a very simple paint box on the pads, "for kids and art's sake" (the owner, 2026-11-12).
 *
 * Pick a colour (hold SHIFT: the pads show the 16 colours as blocks of 2 x 2; tap one), tap pads to paint them, tap a pad
 * that already has that colour to wipe it. Four paintings are kept in flash, one per MUTE row button: tap = load, hold
 * PAINT_HOLD_MS = save. SHIFT + STOP clears the canvas, SHIFT + BROWSER leaves (main.c).
 *
 * v0.51: the colours are the one shared list (main.c FAD_RGB, 0-15), and the palette on the pads is also how tracks,
 * faders, patterns and UNIVERSAL pads get theirs. A painting = 64 pads x 4 bits + 64 bits "is painted" (0 = black) =
 * PAINT_LEN bytes, the same in RAM and in flash; one saved by v0.37-v0.50 (32 bytes, own colours) is converted on loading.
 *
 * Pure C: no hardware, so paint_test.c runs it on the Pi. */
#ifndef PAINT_H
#define PAINT_H
#include <stdint.h>
#include <stdbool.h>

#define PAINT_COLS 16
#define PAINT_BLACK (-1)                    /* a pad with no paint */
#define PAINT_PADS 64
#define PAINT_LEN_V37 (PAINT_PADS / 2)      /* v0.37-v0.50: 2 pads a byte (pad 2k = low nibble), 0 = black */
#define PAINT_LEN (PAINT_PADS / 2 + PAINT_PADS / 8)   /* the same nibbles, then one "is painted" bit a pad */
#define PAINT_SLOTS 4                       /* saved paintings: one per MUTE row button */
#define PAINT_HOLD_MS 1000                  /* hold a row button this long = save */

/* a pad's colour 0-15 or PAINT_BLACK */
int paint_get(const uint8_t *cv, int pad);
void paint_set(uint8_t *cv, int pad, int c);
/* A tap on a pad: paint it `cur`, or wipe it (black) when it already is `cur`. Returns the pad's new colour. */
int paint_tap(uint8_t *cv, int pad, int cur);
/* The palette view: the colour a pad picks. 2 x 2 blocks, red top left, white bottom right. */
int paint_swatch(int pad);
/* an old painting (PAINT_LEN_V37 bytes) -> cv in the shared colours, by name (peach -> pink, brown -> amber) */
void paint_convert(const uint8_t *old, uint8_t *cv);

/* The row buttons: tap = load, hold = save (one button at a time; a second pressed meanwhile is ignored). */
typedef struct { int8_t row; uint8_t done; uint32_t t; } paint_btn_t;
enum { PB_NONE, PB_LOAD, PB_SAVE };
void paint_btn_init(paint_btn_t *b);
int paint_btn(paint_btn_t *b, int row, bool down, uint32_t now, int *slot);   /* PB_LOAD on a short tap's release */
int paint_btn_tick(paint_btn_t *b, uint32_t now, int *slot);                  /* PB_SAVE once, when the hold is long enough */

#endif
