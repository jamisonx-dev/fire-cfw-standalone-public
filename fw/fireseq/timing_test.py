"""The step timing of main.c, run for real on a simulated clock: early / late steps, swing, pattern changes, mutes, TIE,
external clock, STOP, row shift, Note Map. main.c does not build on a PC, so this cuts the functions out of it, unchanged,
and compiles them with stand-ins for the hardware (2026-12-22: until then nothing tested them, only their source text).
    python3 -B timing_test.py            python3 -B timing_test.py --mut   (undo each rule: the test must go red)"""
import os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "main.c"), encoding="utf-8").read().replace("\r\n", "\n")


def cut(a, b, src):
    if src.count(a) != 1:
        sys.exit(f"timing_test: {a!r} is in main.c {src.count(a)} times, not once")
    i = src.index(a)
    return src[i:src.index(b, i)]


def parts(src):
    blk = lambda a: cut(a, "\n}\n", src) + "\n}\n"
    loop = cut("        if (playing) {\n            /* step boundaries", "        crash_stage(ST_EVENTS);", src)
    line = lambda n: re.search(r"^static inline \w+ " + n + r"\(.*$", src, re.M).group(0)
    return "\n".join([
        line("step_prob"), line("step_ratchet"), cut("static const uint8_t GATE_PCT[4]", "\n", src), line("step_gate"),
        cut("#define NOFFS ", "_Static_assert(sizeof offs[0]", src), blk("static void add_off("),
        cut("static uint32_t step_us(void)", "/* ---------- song", src), blk("static void seq_note_on("),
        cut("static void out_cc(uint8_t ch", "/* v0.41 CHOKE GROUPS", src),
        blk("static void mute_apply(uint32_t g)\n"), blk("static int pattern_for_step(uint32_t g)\n"),
        cut("/* Run the whole event at its sounding time", "static void all_notes_off(void)", src), blk("static void all_notes_off(void)"),
        blk("static void row_nudge("), blk("static void map_tracks("),
        "static void loop_pass(uint32_t now)\n{\n" + loop.replace("crash_stage(ST_QUEUES);", "") + "}\n"])


HEAD = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "play.h"
#include "steps.h"
#include "ctl.h"
#include "keys.h"
#define TRACKS 32
#define DTRACKS 16
#define MTRACKS 8
#define XTRACKS 8
#define PAGE 16
#define IN_PERFORM 0
#define BPM G.bpm
#define CURPAT G.cur_pat
static struct { uint16_t bpm; uint8_t cur_pat, swing, clock_out, mute_timing; } G = {120, 0, 50, 0, 0};
static const uint8_t LEVEL_VEL[4] = {0, 60, 100, 127}, PROB_PCT[4] = {100, 75, 50, 25};
static bool playing, ext_playing, dirty, pend_solo_set; static int pending = -1, clock_k, queued_pat = -1, chain_n, chain_i, chain_left, ms_ticks;
static uint32_t grid_us, step_start_us, gstep, ext_even_at, ext_step_len, solo_v, mom_v, pend_flip, pend_solo, mutes, cc_trk, flash_ms[TRACKS], held_since[TRACKS], roll_at[TRACKS];
static int32_t rec_skip[TRACKS]; static uint8_t roll_c1[TRACKS], tnotes[TRACKS], chain[8]; static held_notes_t held_notes[TRACKS];
static int row_delta, undos; static uint8_t map_root; static const char *toast;
static bool is_mel(int t) { return st_mel(t); }
static bool is_cc(int t) { return cc_trk >> t & 1; }
static int tlen(int p, int t) { return steps_len[p][t] ? steps_len[p][t] : 16; }
static uint8_t tnote(int t) { return tnotes[t]; }
static void set_tnote(int t, uint8_t n) { tnotes[t] = n; }
static int tchan(int t) { return t % 16 + 1; }
static int trk_level(int t) { (void)t; return 127; }
static uint8_t lcc; static uint8_t *lock_cc_p(int t) { (void)t; return &lcc; }
static bool mute_bit(int t) { return mutes >> t & 1; }
static void toggle_mute(int t) { mutes ^= 1u << t; }
static bool muted(int t) { return solo_v ? !((solo_v | mom_v) >> t & 1) : mute_bit(t); }
static uint32_t roll_g(int t, uint32_t g) { return ctl_roll_g(g, roll_at[t], roll_c1[t] - 1); }
static int vtrack(int i) { return i < DTRACKS ? i : i < DTRACKS + XTRACKS ? i + MTRACKS : i - XTRACKS; }
static bool rec_held(int t, int P, int s, uint32_t now) { (void)t; (void)P; (void)s; (void)now; return false; }
static uint32_t rnd(void) { return 0; }
static bool fire_held(int i) { (void)i; return false; }
static void midi_send1(uint8_t b) { (void)b; }
static void choke(int t) { (void)t; }
static bool song_active(void) { return false; }
static int song_bar, song_slot; static uint8_t SONG_PAT[1] = {1};
static bool bar_msgs, has_played;
static int pat_bars(int p) { (void)p; return 1; }
static bool tud_midi_mounted(void) { return false; }
static uint8_t sx_cab;
static void tud_midi_stream_write(int c, const uint8_t *b, unsigned n) { (void)c; (void)b; (void)n; }
static int slot_reps(int i) { (void)i; return 1; }
static int song_len(void) { return 1; }
static void song_bar_end(void) {}
static void touched_global(void) {}
static void edited_global(void) {}
static void edited_pattern(int p) { (void)p; }
static void undo_begin(int p, bool rec) { (void)p; (void)rec; undos++; }
static void menu_toast_set(const char *s) { toast = s; }
/* what left the box */
static uint32_t NOW; static struct { uint32_t at; uint8_t s, n, v; } ev[20000]; static int nev;
static void batch_add(uint8_t a, uint8_t b, uint8_t c) { if (nev < 20000) { ev[nev].at = NOW; ev[nev].s = a; ev[nev].n = b; ev[nev].v = c; nev++; } }
static void batch_flush(void) {}
'''
TAIL = r'''
static int checks, fails;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)
#define TICK 100u
static uint32_t T0;
static void put(int p, int t, int s, int off, uint8_t cond)
{
    step_t v = {.b = 2 | 1 << 6, .note = 60, .cond = cond};
    if (off) step_nudge(&v, off);
    steps_write(p, t, s, &v);
}
static void reset(int bpm, int swing, uint32_t t0)
{
    steps_clear_all(); memset(steps_len, 0, sizeof steps_len); playing = ext_playing = false; NOW = t0; all_notes_off();
    memset(held_notes, 0, sizeof held_notes); G.bpm = bpm; G.swing = swing; G.cur_pat = 0; G.mute_timing = 0; queued_pat = -1; pending = -1; gstep = 0;
    mutes = solo_v = mom_v = pend_flip = cc_trk = 0; pend_solo_set = false; ext_even_at = ext_step_len = 0; nev = 0; T0 = t0;
    for (int t = 0; t < TRACKS; t++) tnotes[t] = 36 + t;
}
static void go(void) { nev = 0; playing = true; grid_us = NOW; T0 = NOW; pending = -1; clock_k = 6; }
static void run_to(uint32_t us) { for (; NOW - T0 < us; NOW += TICK) loop_pass(NOW); }
static int hits(int n, uint32_t from, uint32_t to, uint32_t *at)
{
    int c = 0;
    for (int i = 0; i < nev; i++)
        if ((ev[i].s & 0xF0) == 0x90 && ev[i].n == n && ev[i].at - T0 >= from && ev[i].at - T0 < to) { if (at) *at = ev[i].at - T0; c++; }
    return c;
}
static bool near(uint32_t a, uint32_t b) { return a - b + 2 * TICK <= 4 * TICK; }

int main(void)
{
    static const int OFF[] = {-64, -33, -1, 0, 1, 33, 64}, SW[] = {50, 62, 75};
    /* every offset x swing x an even / odd / first / last step, across the loop and across the microsecond counter's wrap */
    for (unsigned w = 0; w < 3; w++) for (unsigned o = 0; o < 7; o++) for (int k = 0; k < 4; k++) {
        int s = (const int[]){0, 5, 8, 15}[k];
        reset(125, SW[w], 0xFFFFFFFFu - 1000000u);
        put(0, 0, s, OFF[o], 0); go(); run_to(120000u * 50);
        uint32_t S = 120000, late = s & 1 ? swing_us() : 0, at = 0, end = 0;
        bool ok = true;
        for (int L = 0; L < 3; L++) {
            int64_t want = (int64_t)(L * 16 + s) * S + late + OFF[o] * (int64_t)S / 128;
            if (want < 0) want = 0;                 /* nothing before PLAY: the very first step 1 is on the grid */
            uint32_t a = want > S / 4 ? (uint32_t)want - S / 4 : 0;
            end = (uint32_t)want + S / 4;
            ok &= hits(36, a, end, &at) == 1 && near(at, (uint32_t)want);
        }
        ok &= hits(36, 0, end, 0) == 3;                /* and nothing in between */
        CHECK(ok, "offset %d swing %d step %d: once per loop, at its time", OFF[o], SW[w], s + 1);
    }
    const uint32_t S = 125000;                      /* 120 bpm from here */
    uint32_t at = 0;
    /* a step late as far as it goes and the next one early as far as it goes: both play */
    reset(120, 50, 5000); put(0, 0, 3, 64, 0); put(0, 0, 4, -64, 0); go(); run_to(S * 8);
    CHECK(hits(36, 0, S * 8, 0) == 2, "+64 then -64 on neighbours: 2 hits");
    /* the main loop held up past the next step (a slow save): the waiting late hit still plays, not lost, not twice */
    reset(120, 50, 5000); put(0, 0, 3, 64, 0); put(0, 0, 4, 64, 0); go(); run_to(S * 3 + S / 4); NOW += S; run_to(S * 8);
    CHECK(hits(36, 0, S * 8, 0) == 2, "a stall over the step boundary loses no hit");
    /* a pattern change at the bar: an early step 1 of the NEW pattern comes in early, once; the old one's does not play */
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); put(1, 1, 0, -32, 0); go(); run_to(S * 4); queued_pat = 1; run_to(S * 20);
    CHECK(hits(37, 0, S * 20, &at) == 1 && near(at, S * 16 - S / 4) && hits(36, S, S * 20, 0) == 0, "queued pattern's early first step");
    /* the change queued only after the early hit's time was planned: still the new pattern's, on the bar at the latest */
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); put(1, 1, 0, -32, 0); go(); run_to(S * 15 + S / 2); queued_pat = 1; run_to(S * 20);
    CHECK(hits(37, S, S * 20, &at) == 1 && near(at, S * 16) && hits(36, S, S * 20, 0) == 0, "pattern queued in the last step: falls back to the bar");
    /* mutes */
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); mutes = 1; go(); run_to(S * 40); CHECK(hits(36, 0, S * 40, 0) == 0, "muted: silent");
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); G.mute_timing = MT_BAR; go(); run_to(S * 4); pend_flip = 1; run_to(S * 40);
    CHECK(hits(36, S, S * 40, 0) == 0, "a mute waiting for the bar also stops that bar's early hit");
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); mutes = 1; G.mute_timing = MT_BAR; go(); run_to(S * 4); pend_flip = 1; run_to(S * 20);
    CHECK(hits(36, 0, S * 20, &at) == 1 && near(at, S * 16 - S / 4), "an unmute waiting for the bar lets its early hit in");
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); put(0, 1, 0, -32, 0); solo_v = 2; go(); run_to(S * 20);
    CHECK(hits(36, 0, S * 20, 0) == 0 && hits(37, 0, S * 20, 0) == 2, "solo: only the solo track's early hits");
    /* an edit after planning: a step removed is not played */
    reset(120, 50, 5000); put(0, 0, 0, -32, 0); go(); run_to(S * 15 + S / 2); steps_set(0, 0, 0, 0, 0); run_to(S * 20);
    CHECK(hits(36, S, S * 20, 0) == 0, "a step cleared just before its early hit is silent");
    /* a condition counts loops the same way for early hits */
    reset(120, 50, 5000); put(0, 0, 0, -32, C_R22); go(); run_to(S * 60);
    CHECK(hits(36, 0, S * 60, 0) == 2 && hits(36, S * 15, S * 17, &at) == 1 && near(at, S * 16 - S / 4), "2:2 with an early step");
    /* STOP while a late hit waits: it never comes, not even after the next PLAY */
    reset(120, 50, 5000); put(0, 0, 0, 64, 0); go(); run_to(S / 4); playing = false; all_notes_off(); pending = -1; gstep = 1; go(); run_to(S * 8);
    CHECK(hits(36, 0, S * 8, 0) == 0, "STOP drops a waiting late hit");
    /* a 4-note chord, tied and early, handed over to the next note: every note-on gets its note-off */
    reset(120, 50, 5000);
    { step_t v = {.b = 2 | 1 << 6, .note = 60, .cond = H_TIE << 6, .ch2 = 4, .ch3 = 7, .ch4 = 11}; step_nudge(&v, -32); steps_write(0, 16, 4, &v); }
    put(0, 16, 8, 32, 0); go(); run_to(S * 12);
    CHECK(hits(64, 0, S * 12, &at) == 1 && near(at, S * 4 - S / 4) && hits(71, 0, S * 12, 0) == 1, "chord: all its notes, early");
    { uint32_t off = 0; for (int i = 0; i < nev; i++) if ((ev[i].s & 0xF0) == 0x80 && ev[i].n == 71) off = ev[i].at - T0; CHECK(near(off, S * 8 + S / 4), "the tie ends when the late note starts"); }
    { int bal[128] = {0}; for (int i = 0; i < nev; i++) { if ((ev[i].s & 0xF0) == 0x90) bal[ev[i].n] = 1; else if ((ev[i].s & 0xF0) == 0x80) bal[ev[i].n] = 0; }
      int hang = 0; for (int i = 0; i < 128; i++) hang += bal[i]; CHECK(!hang, "no hanging note"); }
    /* external clock (steps called by the clock, S apart): once per loop, on time after the first pair */
    for (int o = -48; o <= 48; o += 96) {
        reset(77, 50, 5000); put(0, 0, 6, o, 0); ext_playing = true; T0 = NOW; nev = 0;
        for (; NOW - T0 < S * 40; NOW += TICK) {
            uint32_t e = NOW - T0;
            if (e % S == 0) { if (!(gstep & 1)) { if (ext_even_at) ext_step_len = (NOW - ext_even_at) / 2; ext_even_at = NOW; } play_step(gstep, NOW); gstep++; }
            timing_poll(NOW, false);
        }
        CHECK(hits(36, 0, S * 40, &at) == 3 && near(at, (uint32_t)(S * 38 + o * (int)S / 128)), "external clock, offset %d", o);
    }
    /* row shift: the whole row stops together, feel kept; an empty row makes no undo point */
    reset(120, 50, 5000); put(0, 0, 0, 0, 0); put(0, 0, 1, 45, 0); put(0, 0, 100, -10, 0); undos = 0; row_delta = 0; row_nudge(0, 0, 40);
    { step_t a, b, c; steps_read(0, 0, 0, &a); steps_read(0, 0, 1, &b); steps_read(0, 0, 100, &c);
      CHECK(step_offset(&a) == 19 && step_offset(&b) == 64 && step_offset(&c) == 9 && row_delta == 19 && undos == 1, "row shift stops at the first step that is full"); }
    row_nudge(0, 3, 5); CHECK(undos == 1, "empty row: nothing to undo");
    /* Note Map */
    reset(120, 50, 5000); cc_trk = 1u << 2; tnotes[2] = 99; map_root = 36 - 1; map_tracks(false);
    CHECK(tnotes[0] == 36 && tnotes[1] == 37 && tnotes[2] == 99 && tnotes[3] == 39 && tnotes[24] == 52 && tnotes[31] == 59 && tnotes[16] == 52, "chromatic map: T1-T24 in screen order, CC tracks and M tracks left alone");
    map_tracks(true); CHECK(tnotes[1] == 38 && tnotes[3] == 41 && tnotes[7] == 48 && tnotes[2] == 99, "major map");
    { uint8_t was[TRACKS]; memcpy(was, tnotes, sizeof was); map_root = 110 - 1; map_tracks(false); CHECK(!memcmp(was, tnotes, sizeof was), "a root too high changes nothing"); }
    printf("timing_test: %d checks, %s\n", checks, fails ? "FAILED" : "all passed");
    return fails || checks != EXPECTED;
}
'''
EXPECTED = 105


def run(src, d):
    c = os.path.join(d, "t.c")
    open(c, "w", encoding="utf-8").write(HEAD + parts(src) + TAIL)
    b = subprocess.run(["gcc", "-O1", "-w", "-I" + HERE, f"-DEXPECTED={EXPECTED}", "-fsanitize=bounds", "-fsanitize-undefined-trap-on-error", "-o", d + "/t", c,
                        *[os.path.join(HERE, x) for x in ("play.c", "steps.c", "ctl.c", "keys.c")], "-lm"], capture_output=True, text=True)
    if b.returncode:
        return None, b.stderr
    r = subprocess.run([d + "/t"], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout


MUT = [
    ("        if (skip & (1u << t)) continue;\n", ""),
    ("early_done |= bit;", ""),
    ("    timing_poll(now, true);\n", ""),
    ("    waiting[0] = waiting[1] = early_done = 0;\n", ""),
    ("        timing_poll(now, false);\n", ""),
    ("if (boundary || pattern_for_step(g) != early_pattern || roll_g(t, g) != hit->gp) continue;", "if (boundary) continue;"),
    ("    early_pattern = pattern_for_step(g + 1);", "    early_pattern = CURPAT;"),
    ("    if (!(g & 1)) next += cur_swing_us();\n", ""),
    ("(solo ? !((solo | mom_v) & bit) : mute_bit(t) ^ (due && (pend_flip & bit)))", "(0)"),
    ("mute_bit(t) ^ (due && (pend_flip & bit))", "mute_bit(t)"),
    ("if (!steps_read(early_pattern, t, pos, &hit->step) || !(hit->step.cond & STEP_EARLY)) continue;", ""),
    ("    if (v.cond & STEP_TIMING) v.off = 0;", "    "),
    ("if (v.cond & STEP_LATE) timing_add(", "if (0) timing_add("),
    ("ext_even_at + ((g & 1) ? 2u : 1u) * ext_step_len", "ext_even_at + ext_step_len"),
    ("        d = step_offset(&v) - old;\n", ""),
    ("        if (is_cc(vtrack(i))) continue;\n", ""),
    ("if (note > 127) { menu_toast_set(\"Root too high\"); return; }", ""),
]
if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=os.path.expanduser("~")) as d:
        rc, out = run(SRC, d)
        print(out.strip()[-3000:])
        if rc != 0 or "--mut" not in sys.argv:
            sys.exit(0 if rc == 0 else 1)
        left = 0
        M = MUT
        for a, b in M:
            if a not in SRC:
                print("NOT APPLIED:", a.strip()[:80]); left += 1; continue
            try: rc, out = run(SRC.replace(a, b, 1), d)
            except subprocess.TimeoutExpired: rc = 1
            bad = rc in (0, None); left += bad
            print("GREEN" if rc == 0 else "NO BUILD" if rc is None else "red  ", a.strip()[:80])
        print(f"{len(M) - left}/{len(M)} mutations red")
        sys.exit(1 if left else 0)
