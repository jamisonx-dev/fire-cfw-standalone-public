/* PAINT mode's rules (see paint.h). Pure C. */
#include "paint.h"

int paint_get(const uint8_t *cv, int pad)
{
    if (pad < 0 || pad >= PAINT_PADS || !(cv[PAINT_PADS / 2 + (pad >> 3)] >> (pad & 7) & 1)) return PAINT_BLACK;
    return (cv[pad >> 1] >> ((pad & 1) * 4)) & 0x0F;
}

void paint_set(uint8_t *cv, int pad, int c)
{
    if (pad < 0 || pad >= PAINT_PADS) return;
    int sh = (pad & 1) * 4, bit = 1 << (pad & 7);
    uint8_t *on = &cv[PAINT_PADS / 2 + (pad >> 3)];
    *on = (uint8_t)(c < 0 ? *on & ~bit : *on | bit);
    cv[pad >> 1] = (uint8_t)((cv[pad >> 1] & ~(0x0F << sh)) | ((c < 0 ? 0 : c & 0x0F) << sh));
}

int paint_tap(uint8_t *cv, int pad, int cur)
{
    int c = paint_get(cv, pad) == cur ? PAINT_BLACK : cur;
    paint_set(cv, pad, c);
    return c;
}

int paint_swatch(int pad)
{
    if (pad < 0 || pad >= PAINT_PADS) return 0;
    return (pad / 16 / 2) * 8 + (pad % 16) / 2;          /* two rows of 8 blocks, 2 x 2 pads each */
}

/* v0.37-v0.50's colours by number (0 = black): red orange yellow lime green mint cyan sky blue purple magenta pink peach
   brown white -> the same name in the shared list; peach -> pink, brown -> amber */
void paint_convert(const uint8_t *old, uint8_t *cv)
{
    static const uint8_t TO[16] = {0, 0, 1, 3, 4, 5, 6, 8, 9, 10, 12, 13, 14, 14, 2, 15};
    for (int pad = 0; pad < PAINT_PADS; pad++) {
        int c = (old[pad >> 1] >> ((pad & 1) * 4)) & 0x0F;
        paint_set(cv, pad, c ? TO[c] : PAINT_BLACK);
    }
}

void paint_btn_init(paint_btn_t *b) { b->row = -1; b->done = 0; b->t = 0; }

int paint_btn(paint_btn_t *b, int row, bool down, uint32_t now, int *slot)
{
    if (row < 0 || row >= PAINT_SLOTS) return PB_NONE;
    if (down) {
        if (b->row < 0) { b->row = (int8_t)row; b->done = 0; b->t = now; }
        return PB_NONE;
    }
    if (b->row != row) return PB_NONE;               /* a button that was not the one being held */
    int r = b->done ? PB_NONE : now - b->t >= PAINT_HOLD_MS ? PB_SAVE : PB_LOAD;
    *slot = row;
    b->row = -1;
    return r;
}

int paint_btn_tick(paint_btn_t *b, uint32_t now, int *slot)
{
    if (b->row < 0 || b->done || now - b->t < PAINT_HOLD_MS) return PB_NONE;
    b->done = 1;
    *slot = b->row;
    return PB_SAVE;
}
