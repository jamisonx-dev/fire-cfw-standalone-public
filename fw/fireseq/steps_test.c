/* Host test for steps.c (sparse step storage), on the Pi:
 *   gcc -O2 -Wall -fsanitize=bounds -fsanitize-undefined-trap-on-error -o steps_test steps_test.c steps.c && ./steps_test
 * Every operation is mirrored on a plain dense model (a full step_t per step), and the two must
 * agree after each one: random writes/removals, byte-only edits, pattern copies and clears, save-
 * record round trips, a full pool, malformed records, v0.10 (v1) records, and records written
 * with other entry sizes (older = shorter, future = longer). */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "steps.h"

static step_t ref[ST_PATTERNS][ST_TRACKS][ST_MAXSTEPS];
static uint8_t refl[ST_PATTERNS][ST_TRACKS];
static int fails, checks;
#define CHECK(c, msg) do { checks++; if (!(c)) { printf("FAIL: %s\n", msg); fails++; } } while (0)

static int mel(int t) { return st_mel(t); }
static step_t norm(int t, step_t v)                 /* what the store keeps of a write */
{
    if (!(v.b & 3)) { memset(&v, 0, sizeof v); return v; }
    if (!mel(t)) { v.note = 0; v.ch2 = v.ch3 = v.ch4 = 0; v.held = 0; }   /* (a drum step keeps its start, v0.49) */
    return v;
}
static uint32_t ref_used(void)
{
    uint32_t u = 0;
    for (int p = 0; p < ST_PATTERNS; p++) for (int t = 0; t < ST_TRACKS; t++) {
        int any = 0;
        for (int s = 0; s < ST_MAXSTEPS; s++) if (ref[p][t][s].b & 3) { u += mel(t) ? ST_MEL_SIZE : ST_DRUM_SIZE; any = 1; }
        if (any) u += ST_MAPB;                      /* v0.39s: a track with steps carries its map in the pool; an empty one nothing */
    }
    return u;
}
static int agree(void)
{
    for (int p = 0; p < ST_PATTERNS; p++) for (int t = 0; t < ST_TRACKS; t++) {
        if (steps_len[p][t] != refl[p][t]) return 0;
        for (int s = 0; s < ST_MAXSTEPS; s++) {
            step_t v; steps_read(p, t, s, &v);
            if (memcmp(&v, &ref[p][t][s], sizeof v)) return 0;
            if (steps_get(p, t, s) != ref[p][t][s].b) return 0;
        }
    }
    return steps_used() == ref_used();
}
static step_t rnd_step(void)
{
    step_t v = {(uint8_t)rand(), (uint8_t)(rand() % 128), (uint8_t)(rand() % 16), (uint8_t)(rand() % 129), (int8_t)(rand() % 49 - 24), (int8_t)(rand() % 49 - 24), (uint8_t)(rand() % 128), (int8_t)(rand() % 49 - 24), (uint8_t)rand(), (uint16_t)(rand() % (ST_HELD_MAX + 1))};   /* (vel: v0.40, ch4: v0.43, start + held: v0.49) */
    return v;
}
static void ref_copy(int src, int dst) { memcpy(ref[dst], ref[src], sizeof ref[dst]); memcpy(refl[dst], refl[src], sizeof refl[dst]); }

static uint8_t rec[ST_REC_HDR + ST_POOL + 64];
static uint32_t read_record(int p)
{
    uint32_t len = steps_record_len(p);
    for (uint32_t o = 0; o < len; o += 7) steps_record_read(p, o, rec + o, len - o < 7 ? len - o : 7);   /* odd chunks */
    return len;
}

/* build a record from the dense model with given entry sizes: fmt 1 = the v1 layout (24 tracks), 2 = v2 (24 tracks),
   3 = v3 with nt tracks */
static uint8_t alt[ST_REC_HDR + 10 * ST_TRACKS * ST_MAXSTEPS];
static uint32_t build_record(int p, int fmt, int nt, uint32_t dsz, uint32_t msz)
{
    uint32_t o = 0;
    if (fmt != 3) nt = ST_TRACKS_V2;
    if (fmt != 1) { alt[0] = (uint8_t)fmt; alt[1] = (uint8_t)dsz; alt[2] = (uint8_t)msz; alt[3] = fmt == 3 ? (uint8_t)nt : 0; o = 4; }
    for (int t = 0; t < nt; t++) alt[o++] = refl[p][t];
    for (int t = 0; t < nt; t++)
        for (int w = 0; w < 4; w++) {
            uint32_t m = 0;
            for (int b = 0; b < 32; b++) if (ref[p][t][w * 32 + b].b & 3) m |= 1u << b;
            for (int k = 0; k < 4; k++) alt[o++] = (uint8_t)(m >> (8 * k));
        }
    for (int t = 0; t < nt; t++)
        for (int s = 0; s < ST_MAXSTEPS; s++) {
            step_t v = ref[p][t][s];
            if (!(v.b & 3)) continue;
            uint8_t full[12] = {v.b, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0xCD};   /* bytes past today's fields = a future field */
            if (mel(t)) { full[1] = v.note; full[2] = v.cond; full[3] = v.lock; full[4] = (uint8_t)v.ch2; full[5] = (uint8_t)v.ch3; full[6] = v.vel; full[7] = (uint8_t)v.ch4;
                          full[8] = v.off; full[9] = (uint8_t)v.held; full[10] = (uint8_t)(v.held >> 8); }
            else { full[1] = v.cond; full[2] = v.lock; full[3] = v.vel; full[4] = v.off; full[5] = 0xEE; }
            uint32_t sz = mel(t) ? msz : dsz;
            for (uint32_t k = 0; k < sz; k++) alt[o++] = full[k];
        }
    return o;
}
/* the dense model as it should load from entries cut to dsz / msz bytes, from a record of nt tracks (the rest empty) */
static void ref_truncate(int p, int nt, uint32_t dsz, uint32_t msz)
{
    for (int t = nt; t < ST_TRACKS; t++) { memset(ref[p][t], 0, sizeof ref[p][t]); refl[p][t] = 0; }
    for (int t = 0; t < ST_TRACKS; t++) for (int s = 0; s < ST_MAXSTEPS; s++) {
        step_t *v = &ref[p][t][s];
        if (!(v->b & 3)) continue;
        if (mel(t)) { if (msz < 2) v->note = 0; if (msz < 3) v->cond = 0; if (msz < 4) v->lock = 0; if (msz < 5) v->ch2 = 0; if (msz < 6) v->ch3 = 0; if (msz < 7) v->vel = 0; if (msz < 8) v->ch4 = 0; if (msz < 9) v->off = 0; if (msz < 10) v->held = 0; else if (msz < 11) v->held &= 0xFF; }
        else { if (dsz < 2) v->cond = 0; if (dsz < 3) v->lock = 0; if (dsz < 4) v->vel = 0; if (dsz < 5) v->off = 0; }
    }
}

int main(void)
{
    srand(12345);
    steps_clear_all();
    CHECK(agree() && steps_used() == 0, "empty");
    {
        step_t d = {2, 0, 0, 0, 0, 0}, m = {2, 60, 0, 0, 0, 0}, off = {0, 0, 0, 0, 0, 0};
        CHECK(steps_room() == ST_POOL, "room: an empty pool has all its room free");
        steps_write(0, 0, 5, &d);
        CHECK(steps_room() == ST_POOL - ST_MAPB - ST_DRUM_SIZE, "room: a track's first drum step takes its map (16) + ST_DRUM_SIZE bytes (v0.40: 4)");
        steps_write(0, 0, 9, &d);
        CHECK(steps_room() == ST_POOL - ST_MAPB - 2 * ST_DRUM_SIZE, "room: the next drum step on that track takes ST_DRUM_SIZE bytes");
        steps_write(0, ST_MEL_FIRST, 5, &m);
        CHECK(steps_room() == ST_POOL - 2 * ST_MAPB - 2 * ST_DRUM_SIZE - ST_MEL_SIZE, "room: a melodic track's first step takes 16 + ST_MEL_SIZE bytes (v0.40: 7)");
        steps_saved[1] = 100;                       /* a pattern whose saved record is bigger than what is live still holds its room */
        CHECK(steps_room() == ST_POOL - 2 * ST_MAPB - 2 * ST_DRUM_SIZE - ST_MEL_SIZE - 100, "room: a pattern counts as the larger of its live size and its saved record");
        steps_saved[1] = 0;
        steps_write(0, 0, 5, &off);
        CHECK(steps_room() == ST_POOL - 2 * ST_MAPB - ST_DRUM_SIZE - ST_MEL_SIZE && !steps_track_empty(0), "room: removing one of two steps keeps the map");
        steps_write(0, 0, 9, &off); steps_write(0, ST_MEL_FIRST, 5, &off);
        CHECK(steps_room() == ST_POOL && agree() && steps_used() == 0 && steps_track_empty(0), "room: removing a track's last step gives its map back too");
        steps_write(3, 31, 127, &d);                /* the last block of all (its map must land at the end of the pool) */
        steps_write(3, 31, 0, &d);
        CHECK(steps_get(3, 31, 127) == 2 && steps_get(3, 31, 0) == 2 && steps_used() == ST_MAPB + 2 * ST_DRUM_SIZE && steps_pattern_size(3) == steps_used(),
              "the very last (pattern, track): map + 2 steps, read back in step order");
        steps_write(3, 31, 127, &off); steps_write(3, 31, 0, &off);
        CHECK(steps_used() == 0 && steps_pattern_size(3) == 0, "and emptied again");
    }
    {   /* an untouched store holds no maps: every pattern size 0, every record = head + no data */
        int empty = 1;
        for (int p = 0; p < ST_PATTERNS; p++) if (steps_pattern_size(p) || steps_record_len(p) != ST_REC_HDR) empty = 0;
        CHECK(empty, "an empty track / pattern takes no pool bytes at all (its record is the bare head)");
    }
    step_t one = {2, 60, 0, 0, 0, 0};
    CHECK(steps_get(0, 0, 200) == 0 && !steps_write(0, 0, 200, &one) && !steps_write(ST_PATTERNS, 0, 0, &one), "out of range is refused");

    int ok = 1;
    for (int i = 0; i < 40000; i++) {
        int p = rand() % ST_PATTERNS, t = rand() % ST_TRACKS, s = rand() % ST_MAXSTEPS, op = rand() % 100;
        step_t v = rnd_step();
        if (op < 2) v.b &= ~3;
        if (op < 50) { if (steps_write(p, t, s, &v)) ref[p][t][s] = norm(t, v); }
        else if (op < 60) {                         /* steps_set: keeps the other fields of a lit step */
            if (steps_set(p, t, s, v.b, v.note)) {
                step_t r = ref[p][t][s]; if (!(r.b & 3)) memset(&r, 0, sizeof r);
                r.b = v.b; r.note = v.note; ref[p][t][s] = norm(t, r);
            }
        } else if (op < 66) {
            if (steps_set_byte(p, t, s, v.b)) { step_t r = ref[p][t][s]; if (!(r.b & 3)) memset(&r, 0, sizeof r); r.b = v.b; ref[p][t][s] = norm(t, r); }
        } else if (op < 90) { step_t z = {0}; if (steps_write(p, t, s, &z)) ref[p][t][s] = norm(t, z); }
        else if (op < 93) { uint8_t l = (uint8_t)(rand() % 129); steps_len[p][t] = l; refl[p][t] = l; }
        else if (op < 95) { int q = rand() % ST_PATTERNS; if (steps_copy_pattern(p, q) && p != q) ref_copy(p, q); }
        else if (op < 96) { steps_clear_pattern(p); memset(ref[p], 0, sizeof ref[p]); }
        else {
            int q = rand() % ST_PATTERNS;
            uint32_t len = read_record(p);
            if (steps_record_load(q, rec, len) && p != q) ref_copy(p, q);
        }
        if ((i % 97 == 0 || op >= 90) && !agree()) { ok = 0; printf("  diverged at op %d (kind %d)\n", i, op); break; }
    }
    CHECK(ok && agree(), "40000 random writes / copies / clears / record round trips agree with the dense model");
    CHECK(steps_note(0, 3, 0) == 0, "drum tracks have no note");

    int te = 1;
    for (int t = 0; t < ST_TRACKS; t++) {
        int e = 1;
        for (int p = 0; p < ST_PATTERNS; p++) for (int s = 0; s < ST_MAXSTEPS; s++) if (ref[p][t][s].b & 3) e = 0;
        if (e != steps_track_empty(t)) te = 0;
    }
    CHECK(te, "track_empty matches");

    /* other formats and entry sizes: v1 (1 / 2 bytes), v2 (24 tracks: v0.11-v0.28, the saves on the Fire), short
       and future longer entries, a v3 with fewer tracks than today */
    {
        int fine = 1;
        const uint32_t sizes[][4] = {{1, 24, 1, 2}, {2, 24, 1, 2}, {2, 24, 2, 4}, {2, 24, 3, 6}, {2, 24, 4, 8},
                                     {3, 32, 3, 6}, {3, 32, 4, 8}, {3, 28, 3, 6},
                                     {3, 32, 4, 7}, {3, 32, 5, 9}, {3, 32, 4, 8}, {3, 32, 5, 10}, {3, 32, 4, 9}, {3, 32, 5, 11}, {3, 32, 6, 12}};   /* {format, tracks, dsz, msz}; v0.40-v0.42 = 4 / 7, v0.43 = 4 / 8 (+ ch4), v0.49 = 5 / 11 (+ start, held) */
        for (int k = 0; k < 14; k++) {
            int p = 2, q = 5;
            uint32_t n = build_record(p, (int)sizes[k][0], (int)sizes[k][1], sizes[k][2], sizes[k][3]);
            bool r = sizes[k][0] == 1 ? steps_record_load_v1(q, alt, n) : steps_record_load(q, alt, n);
            if (!r) { printf("  sizes case %d refused\n", k); fine = 0; continue; }
            ref_copy(p, q); ref_truncate(q, (int)sizes[k][1], sizes[k][2], sizes[k][3]);
            if (!agree()) { printf("  sizes case %d disagrees\n", k); fine = 0; }
        }
        CHECK(fine, "v1 / v2 / v3 records, older/shorter and future/longer entries, load as a prefix, the rest zero");
        int had24 = 0;                              /* (the cases above are only meaningful if tracks 24-31 had steps) */
        for (int t = ST_TRACKS_V2; t < ST_TRACKS; t++) for (int s = 0; s < ST_MAXSTEPS; s++) if (ref[2][t][s].b & 3) had24 = 1;
        CHECK(had24, "pattern 3 has steps on tracks 25-32 (so a 24-track record really leaves them empty)");
        uint32_t n = build_record(1, 2, 24, 3, 6);
        alt[0] = 1;
        CHECK(!steps_record_load(4, alt, n), "a record with an unknown format byte is refused");
        alt[0] = 2; alt[3] = 24;
        CHECK(!steps_record_load(4, alt, n), "a v2 record whose byte 3 is not 0 is refused");
        n = build_record(1, 3, 32, 3, 6);
        alt[3] = ST_TRACKS + 1;
        CHECK(!steps_record_load(4, alt, n), "a v3 record with more tracks than the firmware has is refused (never cut)");
        alt[3] = 0;
        CHECK(!steps_record_load(4, alt, n), "a v3 record with 0 tracks is refused");
        CHECK(agree(), "and changes nothing");
    }

    /* fill the pool: the refused write changes nothing */
    int full = 0, unchanged = 1;
    for (int i = 0; i < 400000 && !full; i++) {
        int p = rand() % ST_PATTERNS, t = rand() % ST_TRACKS, s = rand() % ST_MAXSTEPS;
        step_t v = rnd_step(); v.b |= 1;
        if (steps_write(p, t, s, &v)) ref[p][t][s] = norm(t, v);
        else { full = 1; if (!agree()) unchanged = 0; }
    }
    CHECK(full && steps_used() <= ST_POOL && steps_used() > ST_POOL - ST_MAPB - ST_MEL_SIZE, "pool fills up to its size");
    CHECK(unchanged, "a refused write leaves everything as it was");
    CHECK(steps_room() == ST_POOL - steps_used() && steps_room() < ST_MAPB + ST_MEL_SIZE, "room: a full pool has less room than the biggest single write needs (steps_room agrees with steps_used)");
    {
        int src = 0, dst = 1;
        uint32_t ssz = steps_pattern_size(src), dsz = steps_pattern_size(dst);   /* (pool bytes, maps included) */
        bool r = steps_copy_pattern(src, dst);
        CHECK(ssz <= dsz ? r : !r, "copy into a full pool: allowed only if it fits");
        if (r) ref_copy(src, dst);
        CHECK(agree(), "after the copy attempt");
    }

    /* malformed records are refused without touching anything */
    {
        uint32_t len = read_record(3);
        CHECK(!steps_record_load(2, rec, len - 1), "truncated record refused");
        CHECK(!steps_record_load(2, rec, ST_REC_HDR - 1), "too-short record refused");
        if (len > ST_REC_HDR) {
            uint8_t keep = rec[ST_REC_HDR];
            rec[ST_REC_HDR] &= ~3;
            CHECK(!steps_record_load(2, rec, len), "record with an 'off' step byte refused");
            rec[ST_REC_HDR] = keep;
        }
        CHECK(agree(), "refused records changed nothing");
        uint8_t past[4];
        steps_record_read(3, len, past, 4);
        CHECK(past[0] == 0xFF && past[3] == 0xFF, "reading past a record's end gives 0xFF");
    }

    /* v0.12: whatever was last SAVED always fits back into the pool together (a pattern counts as
       max(live, saved)). Random edits + random saves, and at checkpoints: reboot from the saved set. */
    {
        static uint8_t saved_rec[ST_PATTERNS][ST_REC_HDR + ST_POOL];
        static uint32_t saved_len[ST_PATTERNS];
        static uint8_t live_rec[ST_PATTERNS][ST_REC_HDR + ST_POOL];
        steps_clear_all(); memset(steps_saved, 0, sizeof steps_saved);
        memset(ref, 0, sizeof ref); memset(refl, 0, sizeof refl);
        for (int p = 0; p < ST_PATTERNS; p++) { saved_len[p] = read_record(p); memcpy(saved_rec[p], rec, saved_len[p]); }
        int boots_ok = 1, refused = 0;
        for (int i = 0; i < 60000 && boots_ok; i++) {
            int p = rand() % ST_PATTERNS, op = rand() % 1000;
            if (op < 950) {                         /* add steps (mostly), so the pool runs full */
                int t = rand() % ST_TRACKS, s = rand() % ST_MAXSTEPS;
                step_t v = rnd_step(); v.b |= 1;
                if (!steps_write(p, t, s, &v)) refused++;
            } else if (op < 952) {                  /* a pattern is cleared but NOT saved */
                steps_clear_pattern(p);
            } else if (op < 990) {                  /* save pattern p */
                saved_len[p] = read_record(p); memcpy(saved_rec[p], rec, saved_len[p]);
                steps_saved[p] = (uint16_t)steps_pattern_size(p);   /* as main.c does: pool bytes (maps included) */
            } else {                                /* reboot from the saved set, then put the live state back */
                for (int q = 0; q < ST_PATTERNS; q++) { uint32_t l = read_record(q); memcpy(live_rec[q], rec, l); }
                uint8_t lens_back[ST_PATTERNS][ST_TRACKS]; memcpy(lens_back, steps_len, sizeof lens_back);
                steps_clear_all();
                for (int q = 0; q < ST_PATTERNS; q++) if (!steps_record_load(q, saved_rec[q], saved_len[q])) boots_ok = 0;
                steps_clear_all();
                for (int q = 0; q < ST_PATTERNS; q++) {
                    uint32_t l = ST_REC_HDR; /* recompute the live record length from its maps */
                    for (int t = 0; t < ST_TRACKS; t++) for (int w = 0; w < 4; w++) {
                        const uint8_t *m = live_rec[q] + 4 + ST_TRACKS + t * 16 + w * 4;
                        uint32_t x = (uint32_t)m[0] | (uint32_t)m[1] << 8 | (uint32_t)m[2] << 16 | (uint32_t)m[3] << 24;
                        int c = 0; while (x) { c += x & 1; x >>= 1; }
                        l += (uint32_t)c * (mel(t) ? ST_MEL_SIZE : ST_DRUM_SIZE);
                    }
                    if (!steps_record_load(q, live_rec[q], l)) boots_ok = 0;
                }
                memcpy(steps_len, lens_back, sizeof lens_back);
            }
        }
        CHECK(refused > 0, "the pool ran full during the run (the case that matters)");
        CHECK(boots_ok, "after any mix of edits, unsaved clears and saves, the saved set always loads back");
        memset(steps_saved, 0, sizeof steps_saved);
        steps_clear_all();
        memset(ref, 0, sizeof ref); memset(refl, 0, sizeof refl);
    }

    /* v0.29: the bulk copy (undo's snapshot) is byte for byte the record a save writes */
    {
        int same = 1;
        static uint8_t fast[ST_REC_HDR + ST_POOL];
        for (int i = 0; i < 3000; i++) {            /* some content first (the store was just cleared) */
            int p = rand() % ST_PATTERNS, t = rand() % ST_TRACKS, s = rand() % ST_MAXSTEPS;
            step_t v = rnd_step(); v.b |= 1;
            steps_write(p, t, s, &v);
            if (i % 50 == 0) steps_len[p][t] = (uint8_t)(rand() % 129);
        }
        for (int p = 0; p < ST_PATTERNS; p++) {
            uint32_t len = read_record(p), n = steps_record_copy(p, fast);
            if (n != len || memcmp(fast, rec, len)) same = 0;
        }
        CHECK(same, "steps_record_copy == steps_record_read for every pattern (undo snapshots = save records)");
        steps_clear_all();
    }

    /* clear everything, then rebuild a pattern from a saved record into an empty store */
    {
        uint32_t len = read_record(5);
        static uint8_t keep[ST_REC_HDR + ST_POOL]; memcpy(keep, rec, len);
        steps_clear_all();
        memset(ref, 0, sizeof ref); memset(refl, 0, sizeof refl);
        CHECK(steps_record_load(0, keep, len), "record loads into an empty store");
        uint32_t len2 = read_record(0);
        CHECK(len2 == len && !memcmp(rec, keep, len), "and saves back byte-identical");
    }

    printf("%d checks, %s\n", checks, fails ? "FAILED" : "ALL PASSED");
    return fails != 0;
}
