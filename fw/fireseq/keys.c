/* v0.40 key + scale, scale layouts, chords, MUTE mode maps: see keys.h. Pure C, no hardware. */
#include "keys.h"

/* The Launchpad X's 16 scales in its own order (Novation, "Launchpad X Scale Lists"), with the intervals Ableton uses for
   the same names (Novation: the X's scales "match those shown in Components for the Scale Keyboard widget"). */
const char *const KEY_NAME[KEY_SCALES] = {
    "Minor", "Major", "Dorian", "Phrygian", "Mixolydian", "Mel Minor", "Harm Minor", "Bebop Dor",
    "Blues", "Min Penta", "Hung Minor", "Ukr Dorian", "Marva", "Todi", "Whole Tone", "Hirajoshi",
};
static const uint8_t IV[KEY_SCALES][8] = {
    {0, 2, 3, 5, 7, 8, 10},                 /* Minor (natural) */
    {0, 2, 4, 5, 7, 9, 11},                 /* Major */
    {0, 2, 3, 5, 7, 9, 10},                 /* Dorian */
    {0, 1, 3, 5, 7, 8, 10},                 /* Phrygian */
    {0, 2, 4, 5, 7, 9, 10},                 /* Mixolydian */
    {0, 2, 3, 5, 7, 9, 11},                 /* Melodic minor */
    {0, 2, 3, 5, 7, 8, 11},                 /* Harmonic minor */
    {0, 2, 3, 4, 5, 7, 9, 10},              /* Bebop Dorian (8 notes) */
    {0, 3, 5, 6, 7, 10},                    /* Blues */
    {0, 3, 5, 7, 10},                       /* Minor pentatonic */
    {0, 2, 3, 6, 7, 8, 11},                 /* Hungarian minor */
    {0, 2, 3, 6, 7, 9, 10},                 /* Ukrainian Dorian */
    {0, 1, 4, 6, 7, 9, 11},                 /* Marva */
    {0, 1, 3, 6, 7, 8, 11},                 /* Todi */
    {0, 2, 4, 6, 8, 10},                    /* Whole tone */
    {0, 2, 3, 7, 8},                        /* Hirajoshi */
};
static const uint8_t LEN[KEY_SCALES] = {7, 7, 7, 7, 7, 7, 7, 8, 6, 5, 7, 7, 7, 7, 6, 5};

static int sc_ok(int sc) { return sc >= 0 && sc < KEY_SCALES ? sc : KEY_DEFAULT_SCALE; }
int key_len(int sc) { return LEN[sc_ok(sc)]; }
int key_iv(int sc, int i) { sc = sc_ok(sc); return i >= 0 && i < LEN[sc] ? IV[sc][i] : 0; }

int key_class(int root, int sc, int note)
{
    if (note < 0) return 0;
    int pc = ((note - root) % 12 + 12) % 12;
    if (pc == 0) return 2;
    sc = sc_ok(sc);
    for (int i = 1; i < LEN[sc]; i++) if (IV[sc][i] == pc) return 1;
    return 0;
}

int key_base(int root, int near)
{
    int d = ((near - root) % 12 + 12) % 12;
    return near - d;
}

int key_deg_note(int base, int sc, int deg)
{
    sc = sc_ok(sc);
    if (deg < 0) deg = 0;
    return base + 12 * (deg / LEN[sc]) + IV[sc][deg % LEN[sc]];
}

/* overlap codes: chromatic code 0 = index 4 (5 finger), scale code 0 = index 2 (3 finger) */
int nl_scale(int v) { return (v & 3) != 0; }
int nl_ov(int v, int scale)
{
    int code = (scale ? v >> 5 : v >> 2) & 7;
    return scale ? code % OV_N : OV_N - 1 - code % OV_N;   /* v0.40e: scale code 0 = Sequential (his X's scale setting) */
}
int nl_set(int v, int scale, int ov)
{
    v = (v & ~3) | (scale ? 1 : 0);
    if (ov < 0 || ov >= OV_N) return v;
    if (scale) return (v & 0x1F) | ov << 5;
    return (v & ~0x1C) | (OV_N - 1 - ov) << 2;
}

int key_grid_note(int scale, int ov, int base, int root, int sc, int r, int c, int rows)
{
    if (r < 0 || r >= rows || c < 0 || c > 15) return -1;
    int rb = rows - 1 - r, n;               /* rb 0 = the bottom row */
    int b = key_base(root, base);           /* v0.40e: both modes start on the key's root (bottom left), as on the X */
    if (b < 0) b += 12;                     /* (never below note 0) */
    if (!scale) n = b + rb * (ov ? ov + 1 : 16) + c;   /* Sequential: one long run of semitones */
    else {
        int len = key_len(sc), off = ov ? ov + 1 : len;   /* v0.40e Sequential: each row an octave above the one below */
        n = key_deg_note(b, sc, rb * off + c);
    }
    return n >= 0 && n <= 127 ? n : -1;
}

void key_triad(int base, int sc, int deg, uint8_t out[3])
{
    for (int i = 0; i < 3; i++) {
        int n = key_deg_note(base, sc, deg + 2 * i);
        out[i] = (uint8_t)(n < 0 ? 0 : n > 127 ? 127 : n);
    }
}

int key_quality(const uint8_t n[3])
{
    int a = n[1] - n[0], b = n[2] - n[0];
    if (a == 4 && b == 7) return KQ_MAJ;
    if (a == 3 && b == 7) return KQ_MIN;
    return KQ_OTHER;
}

int cslot_make(const uint8_t *notes, int n, uint8_t out[4])
{
    uint8_t s[4]; int k = 0;
    for (int i = 0; i < n && k < 4; i++) {
        int dup = 0;
        for (int j = 0; j < k; j++) if (s[j] == notes[i]) dup = 1;
        if (!dup && notes[i] <= 127) s[k++] = notes[i];
    }
    out[0] = out[1] = out[2] = out[3] = 0;
    if (!k) return 0;
    for (int i = 1; i < k; i++)             /* lowest first: the root */
        for (int j = i; j > 0 && s[j] < s[j - 1]; j--) { uint8_t t = s[j]; s[j] = s[j - 1]; s[j - 1] = t; }
    out[0] = (uint8_t)(s[0] + 1);
    if (k > 1) out[1] = (uint8_t)(s[1] - s[0]);
    if (k > 2) out[2] = (uint8_t)(s[2] - s[0]);
    if (k > 3) out[3] = (uint8_t)(s[3] - s[0]);
    return 1;
}

int cslot_notes(const uint8_t s[4], uint8_t out[4])
{
    if (!s[0] || s[0] > 128) return 0;
    int root = s[0] - 1, n = 0;
    out[n++] = (uint8_t)root;
    for (int i = 1; i < 4; i++) {
        int iv = (int8_t)s[i], v = root + iv;
        if (iv && v >= 0 && v <= 127) out[n++] = (uint8_t)v;
    }
    return n;
}

int mute_pad_index(int r, int c)
{
    if (r < 0 || r > 3 || c < 0 || c > 7) return -1;
    return (3 - r) * 8 + c;
}

int mute_pat_pad(int r, int c)
{
    if (r < 0 || r > 3 || c < 8 || c > 15) return -1;
    return (3 - r) * 8 + c - 8;
}

int mute_due(int timing, uint32_t g)
{
    if (timing == MT_BEAT) return g % 4 == 0;
    if (timing == MT_BAR) return g % 16 == 0;
    return 1;
}

int mgrp_get(const uint8_t *a, int i)
{
    if (i < 0 || i > 31) return 0;
    int v = (a[i >> 1] >> ((i & 1) * 4)) & 15;
    return v <= 8 ? v : 0;
}

void mgrp_set(uint8_t *a, int i, int grp)
{
    if (i < 0 || i > 31 || grp < 0 || grp > 8) return;
    int sh = (i & 1) * 4;
    a[i >> 1] = (uint8_t)((a[i >> 1] & ~(15 << sh)) | (grp << sh));
}
