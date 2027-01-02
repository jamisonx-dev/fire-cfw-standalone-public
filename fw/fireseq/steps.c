#include <string.h>
#include "steps.h"

#define NBLK (ST_PATTERNS * ST_TRACKS)

uint8_t steps_len[ST_PATTERNS][ST_TRACKS];
static uint16_t off[NBLK + 1];                      /* pool offset of each (pattern, track) block; off[NBLK] = bytes used */
static uint8_t pool[ST_POOL];
uint16_t steps_saved[ST_PATTERNS];                  /* pool bytes of each pattern's newest SAVED record (set by main.c from steps_pattern_size) */

const void *const steps_mem[3] = {off, pool, steps_len};

/* field offsets inside an entry */
enum { D_B = 0, D_COND = 1, D_LOCK = 2, D_VEL = 3, D_OFF = 4 };
enum { M_B = 0, M_NOTE = 1, M_COND = 2, M_LOCK = 3, M_CH2 = 4, M_CH3 = 5, M_VEL = 6, M_CH4 = 7, M_OFF = 8, M_HELD = 9 };

static inline int blk(int p, int t) { return p * ST_TRACKS + t; }
static inline bool mel(int t) { return st_mel(t); }
static inline uint32_t esize(int t) { return mel(t) ? ST_MEL_SIZE : ST_DRUM_SIZE; }
static inline bool ok(int p, int t, int s) { return p >= 0 && p < ST_PATTERNS && t >= 0 && t < ST_TRACKS && s >= 0 && s < ST_MAXSTEPS; }

/* v0.39s: a block is EMPTY (0 bytes) or [its 128-bit lit-step map, ST_MAPB bytes, 4 little-endian words][its entries].
   Until v0.39m every (pattern, track) had its map in a fixed 16 KB array, empty or not. */
static inline bool used_blk(int k) { return off[k + 1] != off[k]; }
static inline uint32_t mapw(int k, int w)           /* word w of block k's map (0 for an empty block) */
{
    if (!used_blk(k)) return 0;
    const uint8_t *q = pool + off[k] + 4 * w;
    return (uint32_t)q[0] | (uint32_t)q[1] << 8 | (uint32_t)q[2] << 16 | (uint32_t)q[3] << 24;
}
static inline void set_mapw(int k, int w, uint32_t v)   /* (block k must be in use) */
{
    uint8_t *q = pool + off[k] + 4 * w;
    q[0] = (uint8_t)v; q[1] = (uint8_t)(v >> 8); q[2] = (uint8_t)(v >> 16); q[3] = (uint8_t)(v >> 24);
}
static inline bool lit(int p, int t, int s) { return mapw(blk(p, t), s >> 5) >> (s & 31) & 1u; }

static uint32_t popc(uint32_t v) { v = v - ((v >> 1) & 0x55555555u); v = (v & 0x33333333u) + ((v >> 2) & 0x33333333u); return (((v + (v >> 4)) & 0x0F0F0F0Fu) * 0x01010101u) >> 24; }

/* lit steps of (p, t) before step s */
static uint32_t rank(int p, int t, int s)
{
    int k = blk(p, t);
    uint32_t r = 0;
    for (int w = 0; w < (s >> 5); w++) r += popc(mapw(k, w));
    if (s & 31) r += popc(mapw(k, s >> 5) & ((1u << (s & 31)) - 1u));
    return r;
}
static uint32_t count4(const uint32_t *m) { return popc(m[0]) + popc(m[1]) + popc(m[2]) + popc(m[3]); }
static uint32_t live_size(int p) { return (uint32_t)(off[blk(p, ST_TRACKS)] - off[blk(p, 0)]); }
static uint32_t data_size(int p)                    /* the entries alone (what a saved record carries after its head) */
{
    uint32_t n = live_size(p);
    for (int t = 0; t < ST_TRACKS; t++) if (used_blk(blk(p, t))) n -= ST_MAPB;
    return n;
}

/* Room check: each pattern counts as the larger of its live size and its saved record, so the
   records in flash always fit back into the pool at boot (even if a shrink isn't saved yet).
   true if pattern p can become new_size bytes. */
static bool fits(int p, uint32_t new_size)
{
    uint32_t total = 0;
    for (int q = 0; q < ST_PATTERNS; q++) {
        uint32_t live = q == p ? new_size : live_size(q), sv = steps_saved[q];
        total += live > sv ? live : sv;
    }
    return total <= ST_POOL;
}

/* Pool bytes still free by the same rule fits() uses (each pattern counts as the larger of its live size and its saved
   record): a new lit step is refused exactly when this is smaller than its entry (4 bytes drum, 8 melodic). */
uint32_t steps_room(void)
{
    uint32_t total = 0;
    for (int q = 0; q < ST_PATTERNS; q++) {
        uint32_t live = live_size(q), sv = steps_saved[q];
        total += live > sv ? live : sv;
    }
    return total >= ST_POOL ? 0 : ST_POOL - total;
}

/* open n bytes at pool position pos; blocks after block k move up */
static void open_gap(uint32_t pos, uint32_t n, int k)
{
    memmove(pool + pos + n, pool + pos, off[NBLK] - pos);
    for (int j = k + 1; j <= NBLK; j++) off[j] = (uint16_t)(off[j] + n);
}
static void close_gap(uint32_t pos, uint32_t n, int k)
{
    memmove(pool + pos, pool + pos + n, off[NBLK] - pos - n);
    for (int j = k + 1; j <= NBLK; j++) off[j] = (uint16_t)(off[j] - n);
}

static void pack(int t, const step_t *v, uint8_t *e)
{
    if (mel(t)) { e[M_B] = v->b; e[M_NOTE] = v->note; e[M_COND] = v->cond; e[M_LOCK] = v->lock; e[M_CH2] = (uint8_t)v->ch2; e[M_CH3] = (uint8_t)v->ch3; e[M_VEL] = v->vel; e[M_CH4] = (uint8_t)v->ch4; e[M_OFF] = v->off; e[M_HELD] = (uint8_t)v->held; e[M_HELD + 1] = (uint8_t)(v->held >> 8); }
    else { e[D_B] = v->b; e[D_COND] = v->cond; e[D_LOCK] = v->lock; e[D_VEL] = v->vel; e[D_OFF] = v->off; }
}
static void unpack(int t, const uint8_t *e, step_t *v)
{
    memset(v, 0, sizeof *v);
    if (mel(t)) { v->b = e[M_B]; v->note = e[M_NOTE]; v->cond = e[M_COND]; v->lock = e[M_LOCK]; v->ch2 = (int8_t)e[M_CH2]; v->ch3 = (int8_t)e[M_CH3]; v->vel = e[M_VEL]; v->ch4 = (int8_t)e[M_CH4]; v->off = e[M_OFF]; v->held = (uint16_t)(e[M_HELD] | e[M_HELD + 1] << 8); }
    else { v->b = e[D_B]; v->cond = e[D_COND]; v->lock = e[D_LOCK]; v->vel = e[D_VEL]; v->off = e[D_OFF]; }
    if (v->vel > 127) v->vel = 127;                 /* (a junk byte never sends a bad note-on) */
    if (v->held > ST_HELD_MAX) v->held = ST_HELD_MAX;   /* (nor holds a note for minutes) */
}

uint32_t steps_pattern_size(int p) { return p >= 0 && p < ST_PATTERNS ? live_size(p) : 0; }

void steps_clear_all(void)
{
    memset(steps_len, 0, sizeof steps_len);
    memset(off, 0, sizeof off);
}

void steps_clear_pattern(int p)
{
    if (p < 0 || p >= ST_PATTERNS) return;
    uint32_t a = off[blk(p, 0)], n = off[blk(p, ST_TRACKS)] - a;
    close_gap(a, n, blk(p, ST_TRACKS) - 1);
    for (int t = 1; t < ST_TRACKS; t++) off[blk(p, t)] = (uint16_t)a;   /* (every block empty: its map goes with it) */
}

bool steps_read(int p, int t, int s, step_t *o)
{
    if (!ok(p, t, s) || !lit(p, t, s)) { memset(o, 0, sizeof *o); return false; }
    unpack(t, pool + off[blk(p, t)] + ST_MAPB + rank(p, t, s) * esize(t), o);
    return true;
}

bool steps_write(int p, int t, int s, const step_t *v)
{
    if (!ok(p, t, s)) return false;
    int k = blk(p, t);
    uint32_t e = esize(t), w = (uint32_t)s >> 5, bit = 1u << (s & 31);
    if (!(v->b & 3)) {                              /* off: remove the step */
        if (lit(p, t, s)) {
            if ((uint32_t)(off[k + 1] - off[k]) == ST_MAPB + e) close_gap(off[k], ST_MAPB + e, k);   /* its last step: the block goes, map and all */
            else { close_gap(off[k] + ST_MAPB + rank(p, t, s) * e, e, k); set_mapw(k, (int)w, mapw(k, (int)w) & ~bit); }
        }
        return true;
    }
    if (!lit(p, t, s)) {
        bool first = !used_blk(k);
        uint32_t need = e + (first ? ST_MAPB : 0);  /* a track's first step also brings its map */
        if (off[NBLK] + need > ST_POOL || !fits(p, live_size(p) + need)) return false;
        if (first) {
            open_gap(off[k], ST_MAPB, k);
            memset(pool + off[k], 0, ST_MAPB);
        }
        open_gap(off[k] + ST_MAPB + rank(p, t, s) * e, e, k);
        set_mapw(k, (int)w, mapw(k, (int)w) | bit);
    }
    pack(t, v, pool + off[k] + ST_MAPB + rank(p, t, s) * e);
    return true;
}

uint8_t steps_get(int p, int t, int s) { step_t v; steps_read(p, t, s, &v); return v.b; }
uint8_t steps_note(int p, int t, int s) { step_t v; steps_read(p, t, s, &v); return mel(t) ? v.note : 0; }

bool steps_set(int p, int t, int s, uint8_t b, uint8_t note)
{
    step_t v;
    steps_read(p, t, s, &v);                        /* a lit step keeps its other fields */
    v.b = b; v.note = note;
    return steps_write(p, t, s, &v);
}

bool steps_set_byte(int p, int t, int s, uint8_t b) { return steps_set(p, t, s, b, steps_note(p, t, s)); }

bool steps_copy_pattern(int src, int dst)
{
    if (src < 0 || src >= ST_PATTERNS || dst < 0 || dst >= ST_PATTERNS) return false;
    if (src == dst) return true;
    uint32_t ssz = off[blk(src, ST_TRACKS)] - off[blk(src, 0)];
    uint32_t dsz = off[blk(dst, ST_TRACKS)] - off[blk(dst, 0)];
    if (off[NBLK] - dsz + ssz > ST_POOL || !fits(dst, ssz)) return false;
    steps_clear_pattern(dst);
    uint32_t at = off[blk(dst, 0)];
    open_gap(at, ssz, blk(dst, ST_TRACKS) - 1);     /* only the blocks after dst move */
    uint32_t sa = off[blk(src, 0)];                 /* (after the gap: src may have moved) */
    memcpy(pool + at, pool + sa, ssz);
    for (int t = 1; t < ST_TRACKS; t++) off[blk(dst, t)] = (uint16_t)(at + off[blk(src, t)] - sa);
    memcpy(steps_len[dst], steps_len[src], sizeof steps_len[dst]);   /* (the maps came with the blocks) */
    return true;
}

bool steps_track_used(int p, int t) { return ok(p, t, 0) && used_blk(blk(p, t)); }

bool steps_track_empty(int t)
{
    if (t < 0 || t >= ST_TRACKS) return true;
    for (int p = 0; p < ST_PATTERNS; p++) if (used_blk(blk(p, t))) return false;
    return true;
}

uint32_t steps_used(void) { return off[NBLK]; }

/* ---------- saved records ---------- */

/* The record format is unchanged by v0.39s: every track's map in the head (zeros for an empty track), then the entries
   of all tracks back to back. In the pool each used block holds its map first, so the entries are read around them. */
uint32_t steps_record_len(int p) { return ST_REC_HDR + data_size(p); }

void steps_record_read(int p, uint32_t o, uint8_t *dst, uint32_t n)
{
    uint32_t len = steps_record_len(p);
    int t = 0; uint32_t tstart = 0;                 /* data offset where track t's entries start (walked forward once) */
    for (uint32_t i = 0; i < n; i++, o++) {
        uint8_t v;
        if (o >= len) v = 0xFF;
        else if (o == 0) v = 3;                     /* format */
        else if (o == 1) v = ST_DRUM_SIZE;
        else if (o == 2) v = ST_MEL_SIZE;
        else if (o == 3) v = ST_TRACKS;
        else if (o < 4 + ST_TRACKS) v = steps_len[p][o - 4];
        else if (o < ST_REC_HDR) { uint32_t m = o - 4 - ST_TRACKS; v = (uint8_t)(mapw(blk(p, (int)(m / 16)), (int)(m % 16 / 4)) >> (8 * (m % 4))); }
        else {
            uint32_t d = o - ST_REC_HDR;
            for (;;) {                              /* (d < data_size: some track holds it) */
                int k = blk(p, t);
                uint32_t dl = used_blk(k) ? (uint32_t)(off[k + 1] - off[k]) - ST_MAPB : 0;
                if (d < tstart + dl) { v = pool[off[k] + ST_MAPB + d - tstart]; break; }
                tstart += dl; t++;
            }
        }
        dst[i] = v;
    }
}

uint32_t steps_record_copy(int p, uint8_t *dst)
{
    uint32_t len = steps_record_len(p), at = ST_REC_HDR;
    steps_record_read(p, 0, dst, ST_REC_HDR);       /* the head + lengths + maps (small) */
    for (int t = 0; t < ST_TRACKS; t++) {           /* the entries, a block at a time (undo's snapshot: no byte loop) */
        int k = blk(p, t);
        if (!used_blk(k)) continue;
        uint32_t dl = (uint32_t)(off[k + 1] - off[k]) - ST_MAPB;
        memcpy(dst + at, pool + off[k] + ST_MAPB, dl);
        at += dl;
    }
    return len;
}

/* Load lengths + maps + entries of size dsz (drum) / msz (melodic) for the record's first nt tracks (the rest
   start empty): each entry's first min(stored, current) bytes are kept and the rest zeroed (fields are only
   ever appended). */
static bool load_body(int p, int nt, const uint8_t *lens, const uint8_t *maps, const uint8_t *d, uint32_t dlen, uint32_t dsz, uint32_t msz)
{
    if (!dsz || !msz || nt < 1 || nt > ST_TRACKS) return false;
    uint32_t m[ST_TRACKS][4], have = 0, need = 0;
    memset(m, 0, sizeof m);
    for (int t = 0; t < nt; t++) {
        for (int w = 0; w < 4; w++) {
            const uint8_t *q = maps + t * 16 + w * 4;
            m[t][w] = (uint32_t)q[0] | (uint32_t)q[1] << 8 | (uint32_t)q[2] << 16 | (uint32_t)q[3] << 24;
        }
        have += count4(m[t]) * (mel(t) ? msz : dsz);
        if (count4(m[t])) need += ST_MAPB + count4(m[t]) * esize(t);   /* v0.39s: a used block carries its map */
    }
    if (have != dlen) return false;                 /* maps and data disagree */
    for (uint32_t i = 0, t = 0; t < (uint32_t)nt; t++) {   /* every stored step must be lit (level != 0) */
        uint32_t sz = mel((int)t) ? msz : dsz, c = count4(m[t]);
        for (uint32_t j = 0; j < c; j++, i += sz) if (!(d[i] & 3)) return false;
    }
    uint32_t cur = off[blk(p, ST_TRACKS)] - off[blk(p, 0)];
    if (off[NBLK] - cur + need > ST_POOL || !fits(p, need)) return false;
    steps_clear_pattern(p);
    uint32_t at = off[blk(p, 0)];
    open_gap(at, need, blk(p, ST_TRACKS) - 1);
    memset(pool + at, 0, need);
    uint32_t src = 0, dstp = at;
    for (int t = 0; t < ST_TRACKS; t++) {
        off[blk(p, t)] = (uint16_t)dstp;
        uint32_t sz = mel(t) ? msz : dsz, e = esize(t), c = count4(m[t]), k = sz < e ? sz : e;
        if (!c) continue;                           /* an empty track: an empty block */
        for (int w = 0; w < 4; w++) { uint8_t *q = pool + dstp + 4 * w; q[0] = (uint8_t)m[t][w]; q[1] = (uint8_t)(m[t][w] >> 8); q[2] = (uint8_t)(m[t][w] >> 16); q[3] = (uint8_t)(m[t][w] >> 24); }
        dstp += ST_MAPB;
        for (uint32_t j = 0; j < c; j++, src += sz, dstp += e) memcpy(pool + dstp, d + src, k);
    }
    for (int t = 0; t < ST_TRACKS; t++) steps_len[p][t] = t < nt && lens[t] <= ST_MAXSTEPS ? lens[t] : 0;
    return true;
}

bool steps_record_load(int p, const uint8_t *rec, uint32_t len)
{
    if (p < 0 || p >= ST_PATTERNS || len < 4) return false;
    int nt;
    if (rec[0] == 3) nt = rec[3];                   /* v3: the record says how many tracks it holds */
    else if (rec[0] == 2 && rec[3] == 0) nt = ST_TRACKS_V2;
    else return false;
    if (nt < 1 || nt > ST_TRACKS) return false;     /* (more tracks than this firmware has: refused, never cut) */
    uint32_t hdr = 4u + (uint32_t)nt * 17u;
    if (len < hdr) return false;
    return load_body(p, nt, rec + 4, rec + 4 + nt, rec + hdr, len - hdr, rec[1], rec[2]);
}

bool steps_record_load_v1(int p, const uint8_t *rec, uint32_t len)
{
    if (p < 0 || p >= ST_PATTERNS || len < ST_REC_HDR_V1) return false;
    return load_body(p, ST_TRACKS_V2, rec, rec + ST_TRACKS_V2, rec + ST_REC_HDR_V1, len - ST_REC_HDR_V1, 1, 2);
}

/* ---------- old full-size saves ---------- */

bool steps_convert_full(int p, const uint8_t *r, uint32_t len)
{
    steps_clear_pattern(p);
    memset(steps_len[p], 0, sizeof steps_len[p]);
    for (int t = 0; t < ST_MEL_FIRST; t++) {
        if (len >= 16u + (uint32_t)(t + 1) * ST_MAXSTEPS) {
            steps_len[p][t] = r[t] <= ST_MAXSTEPS ? r[t] : 0;
            for (int s = 0; s < ST_MAXSTEPS; s++) {
                uint8_t b = r[16 + t * ST_MAXSTEPS + s];
                if ((b & 3) && !steps_set(p, t, s, b, 0)) return false;
            }
        }
    }
    if (len >= 4120u)                               /* v0.9 melodic part: len_m @2064, step_m @2072, note_m @3096 */
        for (int i = 0; i < (ST_MEL_END - ST_MEL_FIRST); i++) {
            steps_len[p][ST_MEL_FIRST + i] = r[2064 + i] <= ST_MAXSTEPS ? r[2064 + i] : 0;
            for (int s = 0; s < ST_MAXSTEPS; s++) {
                uint8_t b = r[2072 + i * ST_MAXSTEPS + s];
                if ((b & 3) && !steps_set(p, ST_MEL_FIRST + i, s, b, r[3096 + i * ST_MAXSTEPS + s])) return false;
            }
        }
    return true;
}
