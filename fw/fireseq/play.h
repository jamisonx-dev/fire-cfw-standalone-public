/* What one step of one track sends: the decision logic of playback, kept free of hardware so the
 * host test (play_test.c) can run it. main.c does the timing (gates, ratchets, swing).
 *
 * Step condition byte (step_t.cond): bits 0-3 condition, 4-5 manual timing, bits 6-7 hold mode.
 * Conditions count the TRACK's own loops (steps played / its length) since PLAY from the start.
 */
#ifndef PLAY_H
#define PLAY_H
#include <stdint.h>
#include <stdbool.h>
#include "steps.h"

enum { C_NONE, C_R12, C_R22, C_R13, C_R23, C_R33, C_R14, C_R24, C_R34, C_R44, C_FIRST, C_NFIRST, C_FILL, C_NFILL, C_COUNT };
extern const char *const COND_NAME[C_COUNT];
enum { H_NONE, H_TIE, H_SLIDE };
static inline int cond_of(uint8_t c) { int k = c & 0x0F; return k < C_COUNT ? k : C_NONE; }
static inline int hold_of(uint8_t c) { int h = c >> 6; return h <= H_SLIDE ? h : H_NONE; }

/* Reuse the recorded start byte. Untagged starts retain the full 0..255 REC range. */
enum { STEP_EARLY = 0x20, STEP_LATE = 0x10, STEP_TIMING = 0x30, SHIFT_LIMIT = 64 };
static inline int step_offset(const step_t *v) { return v->cond & STEP_EARLY ? -v->off : v->off; }
bool step_nudge(step_t *v, int delta);

bool cond_ok(int cond, uint32_t iter, bool fill); /* iter = how many times the track has looped */

typedef struct { uint8_t note[4], n, chan, mode; } held_notes_t;   /* (v0.43: 4 notes) */   /* notes a TIE / SLIDE step is holding */
typedef struct {
    void (*cc)(uint8_t ch, uint8_t cc, uint8_t value);
    void (*on)(uint8_t ch, uint8_t note, uint8_t vel);
    void (*off)(uint8_t ch, uint8_t note);
} play_out_t;

/* Play a lit step that passed its condition and chance: the lock CC (if the step has a value and the
 * track a CC), then its notes (the drum note, or the melodic note + chord: up to 4 since v0.43), handing over from what a
 * previous TIE / SLIDE step holds in *h:
 *   - a note already held carries on (no restrike);
 *   - after a TIE the other held notes end BEFORE the new ones start;
 *   - after a SLIDE they end AFTER the new ones start (legato, so mono synths glide).
 * If this step is itself TIE / SLIDE, its notes go into *h (held until the track's next note) and
 * the return is 0. Otherwise *h is emptied and the notes are returned in notes[] for main.c to gate. */
int play_step_notes(const step_t *v, bool mel, uint8_t drum_note, uint8_t ch, uint8_t lock_cc, uint8_t vel,
                    held_notes_t *h, const play_out_t *o, uint8_t notes[4]);
void play_release(held_notes_t *h, const play_out_t *o);   /* end whatever *h holds */

/* External clock: called on each clock tick, pos = tick within the 12-tick pair of steps, late = how
   many ticks the swung (odd) step is delayed. true = play the next step now. The even step plays on
   tick 0; the odd one once per pair, at its tick or later (never skipped or doubled when swing moves). */
bool ext_tick_plays(int pos, int late, bool *odd_due);
/* REC: the step nearest to `now` by when it SOUNDS. r = the step that last started, tr its straight-
   grid time, S the step length, W the swing delay of odd steps (all us). Looks at r-1, r, r+1. */
uint32_t nearest_sounding_step(uint32_t r, uint32_t tr, uint32_t S, uint32_t W, uint32_t now);
/* v0.49 REC with quantize OFF: the step that last SOUNDED at or before `now` (r - 1 .. r + 1, the same steps as
   nearest_sounding_step looks at) and, in *off, how long after it the note came, in 1/128 of a step (at most 255). */
uint32_t loose_step(uint32_t r, uint32_t tr, uint32_t S, uint32_t W, uint32_t now, uint8_t *off);
/* v0.49: u (1/128 step units) as microseconds at S us a step (32-bit safe up to 512 steps of 1 s) */
uint32_t units_us(uint32_t u, uint32_t S);
/* v0.49: a note held held_us at S us a step, in 1/128 step: at least 1, at most max_u; 0 = no tempo (S 0) */
uint32_t held_units(uint32_t held_us, uint32_t S, uint32_t max_u);

#endif
