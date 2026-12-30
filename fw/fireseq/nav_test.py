"""The mode buttons of main.c, run for real: every button's two views, PATTERN/SONG's way through the song editor / host /
DAW mode and back, and the chain saved as a song (v0.51). Cuts the functions out of main.c, unchanged, like timing_test.py.
    python3 -B nav_test.py            python3 -B nav_test.py --mut   (undo each rule: the test must go red)"""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(os.path.join(HERE, f), encoding="utf-8").read().replace("\r\n", "\n")
SRC = rd("main.c")
EXPECTED = 106


def cut(a, b, src):
    if src.count(a) != 1:
        sys.exit(f"nav_test: {a!r} is in the source {src.count(a)} times, not once")
    i = src.index(a)
    return src[i:src.index(b, i)]


def parts(src):
    blk = lambda a, s=src: cut(a, "\n}\n", s) + "\n}\n"
    ev = src[re.search(r"^static void [^\n;]*handle_events\([^\n;]*\n\{", src, re.M).start():]
    rel = cut("        if (!down && idx == IN_PERFORM", "        switch (idx) {", ev)
    cases = (cut("        case IN_PLAY:\n", "        case IN_PATSONG:  ", ev) + cut("        case IN_PATSONG:  ", "        case IN_REC:\n", ev) + cut("        case IN_PERFORM: perform_down_ms", "        case IN_SELECT:", ev)
             + cut("        case IN_SELECT:  ", "        case IN_ALT:  ", ev))
    song = cut("static inline uint8_t *song_pat_a(void)", "/* Called on every 16-step bar", src)
    return "\n".join([song, blk("static void set_mode(int m)\n{"), "static bool back_vol;\n" + blk("static void back_here(void)"),
                      blk("static void go_back(void)"), blk("static void song_open(void)"), blk("static void launch(int p, int how)"),
                      blk("static void chain_save(void)"), cut("static const uint8_t TRK_COL_DEF[8]", "static const uint8_t *trk_rgb", src), cut("static int pat_col_idx(int p)", "\n", src) + "\n", cut("enum { UC_ROOT", "\n", src) + "\n", cut("static const char UC_NAME[]", "\n", src) + "\n",
                      blk("static void __attribute__((noinline)) tint("), blk("static void __attribute__((noinline)) recol("), blk("static int chord_part(int r, int c)"), blk("static void __attribute__((noinline)) pm_color(int pad)"), blk("static void pm_mode(int m)"),
                      "static void pm_btn(int idx)\n{\n" + cut("        case IN_STEP: pm_mode(MODE_STEP); break;", "        default: break;", src).join(["switch (idx) {\n", "default: break;\n}\n}\n"]), blk("static void hostm_leave(const char *why)"), blk("static void count_begin(uint32_t now)"), blk("static void count_tick(uint32_t now)"),
                      cut("static bool host_here(void)", "\n", src) + "\nstatic void hold_poll(void)\n{\n" + cut("    if (held_row >= 0 && ctl_held_long(", "    ctl_hold_age(", src).split("\n", 1)[1] + "}\n",
                      "static void ev(int idx, bool down)\n{\n    do {\n" + rel + "        switch (idx) {\n" + cases + "        default: break;\n        }\n    } while (0);\n}\n"])


HEAD = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "fire_map.h"
#include "ctl.h"
#include "paint.h"
#include "uni.h"
#include "keys.h"
enum { MODE_STEP, MODE_NOTE, MODE_DRUM, MODE_FADER, MODE_UNI, MODE_DAW, MODE_CHORD, MODE_MUTE };
#define SLOTS 16
#define PATTERNS 32
#define TRACKS 32
#define UNI_EDIT_BTN IN_ALT
static struct { uint8_t trk_col[32], ui_col[20], pat_col[32], fad_col[32], fad_n, uni_page, song_cur, song_on, song_pat[16], song_rep[16], songx_pat[7][16], songx_rep[7][16]; } G;
static int mode, back_mode, perf_last = MODE_MUTE, note_last = MODE_NOTE, drum_last = MODE_DRUM, slot_held, row_consumed, song_sel, song_slot, song_bar, queued_pat = -1, CURPAT;
static bool song_edit, trkvol, trkvol_last, pick_on, dawm, hostm, hostm_flush, hostm_kept, bar_msgs, playing, ext_playing, dirty, step_down, step_used, ps_down, ps_used, accent_on, audition_on, mounted = true;
#define PS_HOLD_MS 400
static uint32_t ps_ms, ms_ticks = 1000, perform_down_ms, dawm_seen, mom_v, uni_held; static int uni_ed, uni_copy_src = -1, led_dual, tap_n, edits, jumps;
static bool rec_arm, count_lit, ext_clock; static int count_n, starts, pauses; static uint32_t count_us, started_at, now;
static int picker_sel, usets, view_top, fad_top, dpage; static bool pm_view, uhas; static uint8_t paint_cur; static uint8_t uent[UNI_ENT];

static const uint8_t FAD_RGB[16][3] = {{7, 0, 0}};
static int vtrack(int i) { return i; } static int crow_track(int r) { return 24 + r; } static int kb_note(int r, int c) { return r == 3 ? -1 : c; }
static int key_root(void) { return 0; } static int key_sc(void) { return 0; } static int key_class_(int n) { return n == 0 ? 2 : n == 2 ? 1 : 0; }
#define key_class(r, s, n) key_class_(n)
static int chord_q; static bool chord_pad_notes(int c, uint8_t nt[4]) { (void)nt; chord_q = c == 0 ? KQ_MAJ : c == 1 ? KQ_MIN : 99; return c < 7; }
static int grid_at(int c) { return dpage * 4 + c / 4; }
static const char *track_name(int t) { static char b[8]; sprintf(b, "T%d", t + 1); return b; }
static const uint8_t *uni_entry(int pg, int key) { (void)pg; (void)key; return uhas ? uent : 0; }
static bool uni_set(int pg, int key, const uint8_t *e, bool del) { (void)pg; (void)key; (void)del; memcpy(uent, e, UNI_ENT); usets++; return true; }
static void edited_global(void);
static uint8_t chain[16]; static int chain_n, chain_i, chain_left, chain_song, bars[PATTERNS]; static bool held[IN_COUNT];
static char status_line[64]; static struct { int n; } held_notes[TRACKS], OUT;
static char *cat(char *o, const char *s) { strcpy(o, s); return o + strlen(o); }
static char *cat_int(char *o, int v) { return o + sprintf(o, "%d", v); }
static void status_brief(const char *m) { strcpy(status_line, m); }
static bool fire_held(int i) { return held[i]; }
static bool tud_midi_mounted(void) { return mounted; }
static bool picker; static bool picker_on(void) { return picker; }
static bool step_mod(void) { return step_down && fire_held(IN_STEP); }
static bool fader_mode(void) { return mode == MODE_FADER || mode == MODE_DAW; }
static bool uni_unsaved(void) { return false; }
static int pat_bars(int p) { return bars[p] ? bars[p] : 1; }
static void hold_clear(void) {} static void uni_edit_end(void) {} static void uni_latch_off(int k) { (void)k; } static void leds_clear(void) {}
static void hostm_say(void) {} static void tap_tempo(void) { tap_n++; } static void jump_tracks(void) { jumps++; }
static void touched_global(void) {} static void edited_global(void) { edits++; }
static void play_release(void *a, void *b) { (void)a; (void)b; } static void batch_flush(void) {}
static void back_here(void); static void go_back(void); static uint32_t step_us(void) { return 125000; } static void clock_out_toggle(void) {}
static void stop(bool rewind) { count_n = 0; playing = false; if (rewind) pauses++; } static void start(uint32_t t) { starts++; started_at = t; playing = true; }
static void hostm_enter(void) { back_here(); ps_down = song_edit = trkvol = false; hostm = true; hostm_kept = false; }   /* (the real ones let go of held notes too) */
static void dawm_enter(void);
'''

MAIN = r'''
static void dawm_enter(void) { back_here(); song_edit = trkvol = false; dawm = true; set_mode(MODE_DAW); }
static int nok, n;
#define CK(c, m) do { n++; if (c) nok++; else printf("FAIL %s (mode %d song %d trkvol %d host %d daw %d '%s')\n", m, mode, song_edit, trkvol, hostm, dawm, status_line); } while (0)
static void dn(int i) { held[i] = true; ev(i, true); }
static void up(int i) { held[i] = false; ev(i, false); }
static void tap(int i) { dn(i); ms_ticks += 50; up(i); ms_ticks += 50; }
static void dawm_out(void) { dawm = false; go_back(); }     /* what dawm_leave does with the view */
#define AT(m, s, t) (mode == (m) && song_edit == (s) && trkvol == (t))
int main(void)
{
    /* the second views */
    tap(IN_NOTE);    CK(AT(MODE_NOTE, 0, 0), "NOTE = the keyboard");  tap(IN_NOTE); CK(AT(MODE_CHORD, 0, 0), "NOTE again = CHORD");
    tap(IN_DRUM);    CK(AT(MODE_DRUM, 0, 0), "DRUM = the groups");    tap(IN_DRUM); CK(AT(MODE_UNI, 0, 0), "DRUM again = UNIVERSAL");
    tap(IN_DRUM);    CK(AT(MODE_DRUM, 0, 0), "DRUM a 3rd time = the groups"); tap(IN_DRUM);
    dn(IN_PERFORM);  CK(mode == MODE_UNI, "PERFORM pressed: nothing yet (it may be a FILL)"); ms_ticks += 50; up(IN_PERFORM);
    CK(AT(MODE_MUTE, 0, 0), "PERFORM tapped = PERFORM mode"); tap(IN_PERFORM); CK(AT(MODE_FADER, 0, 0), "PERFORM again = FADERS");
    tap(IN_DRUM);    CK(AT(MODE_UNI, 0, 0), "DRUM reopens UNIVERSAL, left last"); tap(IN_PERFORM); CK(AT(MODE_FADER, 0, 0), "PERFORM reopens FADERS, left last");
    tap(IN_PERFORM); CK(AT(MODE_MUTE, 0, 0), "PERFORM from FADERS = PERFORM mode");
    dn(IN_PERFORM); ms_ticks += 500; up(IN_PERFORM); CK(AT(MODE_MUTE, 0, 0), "PERFORM held (FILL) changes no view");
    tap(IN_STEP);    CK(AT(MODE_STEP, 0, 0), "STEP = the steps"); tap(IN_STEP); CK(AT(MODE_STEP, 0, 1), "STEP again = the track faders");
    held[IN_SHIFT] = true; int m0 = mode; tap(IN_DRUM); held[IN_SHIFT] = false; CK(tap_n == 1 && mode == m0, "SHIFT + DRUM = tap tempo, no mode change");
    /* PATTERN/SONG with nothing connected: the song editor and back to the exact view */
    tap(IN_PATSONG); CK(AT(MODE_STEP, 1, 0), "PATTERN/SONG = the song editor"); tap(IN_PATSONG); CK(AT(MODE_STEP, 0, 1), "again = back to the track faders");
    tap(IN_STEP); tap(IN_PATSONG); tap(IN_PATSONG); CK(AT(MODE_STEP, 0, 0), "back to the steps");
    static const int B[] = {IN_NOTE, IN_DRUM, IN_PERFORM}, V[3][2] = {{MODE_NOTE, MODE_CHORD}, {MODE_DRUM, MODE_UNI}, {MODE_MUTE, MODE_FADER}};
    for (int b = 0; b < 3; b++) for (int v = 0; v < 2; v++) {
        for (int k = 0; k < 3 && mode != V[b][v]; k++) tap(B[b]);
        tap(IN_PATSONG); bool ed = AT(MODE_STEP, 1, 0); tap(IN_PATSONG);
        CK(ed && AT(V[b][v], 0, 0), "song editor from any view, and back to it");
    }
    tap(IN_STEP); if (trkvol) tap(IN_STEP); tap(IN_STEP); tap(IN_PATSONG); tap(IN_NOTE); tap(IN_STEP); CK(AT(MODE_STEP, 0, 1), "leaving the song editor by NOTE keeps STEP's own view");
    tap(IN_STEP); tap(IN_PATSONG); tap(IN_STEP); CK(AT(MODE_STEP, 0, 0), "STEP in the song editor = the steps");
    /* connected */
    while (mode != MODE_CHORD) tap(IN_NOTE);
    dawm_seen = 5; tap(IN_PATSONG); tap(IN_PATSONG); CK(dawm && !hostm, "a DAW has spoken: 2nd press = DAW mode"); dawm_out(); CK(AT(MODE_CHORD, 0, 0), "out of DAW mode: CHORD again, not the song editor");
    bar_msgs = true; dn(IN_PATSONG); CK(AT(MODE_CHORD, 0, 0) && !hostm, "a host is there: nothing moves on the press"); ms_ticks += 100; hold_poll(); up(IN_PATSONG);
    CK(hostm && !dawm && !song_edit, "a host is there: one tap = host mode, never the song editor (also with a DAW)");
    CK(hostm_kept, "entered by the button: 5 s of silence ends it"); hostm_leave("host off"); CK(AT(MODE_CHORD, 0, 0) && !hostm && !strcmp(status_line, "host off"), "out of host mode: CHORD again");
    mounted = false; tap(IN_PATSONG); tap(IN_PATSONG); CK(AT(MODE_CHORD, 0, 0) && !hostm, "no USB host: just back"); mounted = true;
    dn(IN_PATSONG); ms_ticks += 399; hold_poll(); CK(AT(MODE_CHORD, 0, 0), "held 399 ms: not yet"); ms_ticks++; hold_poll(); CK(AT(MODE_STEP, 1, 0), "held 0.4 s: the song editor, while still held");
    ms_ticks += 900; hold_poll(); up(IN_PATSONG); CK(AT(MODE_STEP, 1, 0) && !hostm, "letting go after that changes nothing");
    dn(IN_PATSONG); ms_ticks += 500; hold_poll(); up(IN_PATSONG); CK(AT(MODE_CHORD, 0, 0) && !hostm, "held again = back to where it was opened");
    dn(IN_PATSONG); ms_ticks += 500; hold_poll(); up(IN_PATSONG); tap(IN_PATSONG); CK(hostm, "a tap in the song editor = host mode"); hostm_leave("x"); CK(AT(MODE_CHORD, 0, 0), "and back to the view before both");
    dn(IN_PATSONG); hostm_enter(); hostm_leave("x"); ms_ticks += 500; hold_poll(); CK(AT(MODE_CHORD, 0, 0), "a press host mode took over from never opens the song editor later");
    tap(IN_PERFORM); if (mode != MODE_MUTE) tap(IN_PERFORM); dn(IN_PATSONG); ms_ticks += 500; hold_poll(); CK(AT(MODE_MUTE, 0, 0), "PERFORM mode with a host: held = still waiting for patterns"); up(IN_PATSONG); CK(AT(MODE_STEP, 1, 0) && !hostm, "let go without any = the song editor");
    dn(IN_PATSONG); ms_ticks += 500; hold_poll(); up(IN_PATSONG); dn(IN_PATSONG); ps_used = true; up(IN_PATSONG); CK(AT(MODE_MUTE, 0, 0) && !hostm, "PERFORM mode with a host: a chain tapped = stays"); tap(IN_PATSONG); CK(hostm, "PERFORM mode with a host: a tap = host mode"); hostm_leave("x");
    tap(IN_STEP); if (!trkvol) tap(IN_STEP); hostm_enter(); hostm_leave("host gone"); CK(AT(MODE_STEP, 0, 1), "host mode from the menu / the ORC: back to the same view too");
    dn(IN_PATSONG); ms_ticks += 500; hold_poll(); up(IN_PATSONG); hostm_enter(); hostm_leave("x"); CK(AT(MODE_STEP, 0, 1), "the ORC takes over from the song editor: back to the view before it");
    bar_msgs = false; dawm_seen = 0;
    /* chains */
    while (mode != MODE_MUTE) tap(IN_PERFORM);
    tap(IN_SELECT); CK(!strcmp(status_line, "no chain") && !edits, "SELECT with no chain saves nothing");
    bars[4] = 4; bars[9] = 2;
    dn(IN_PATSONG); launch(4, 1); ps_used = true; launch(9, 1); launch(4, 1); up(IN_PATSONG);
    CK(AT(MODE_MUTE, 0, 0) && chain_n == 3 && !song_len() && !edits, "a chain: stays in PERFORM mode, saved nowhere by itself");
    G.song_on = 1; tap(IN_SELECT);
    CK(G.song_cur == 0 && song_len() == 3 && G.song_pat[0] == 5 && G.song_pat[1] == 10 && G.song_pat[2] == 5 && G.song_rep[0] == 4 && G.song_rep[1] == 2 && !strcmp(status_line, "chain>song 1"), "push SELECT: the chain = song 1, each pattern's bars");
    CK(chain_n == 3 && !song_active() && edits == 1, "the chain plays on; no song takes over; the save is asked for");
    tap(IN_SELECT); CK(edits == 1 && G.song_cur == 0 && !G.songx_pat[0][0], "pushed twice: one song");
    launch(2, 1); G.song_cur = 3; G.songx_pat[2][0] = 7; G.songx_pat[3][0] = 7; tap(IN_SELECT);
    CK(G.song_cur == 2 && G.songx_pat[1][3] == 3 && song_len() == 4 && G.songx_pat[2][0] == 7 && G.songx_pat[2][1] == 0, "songs 4, 5 taken: the nearest empty one (3), nothing overwritten");
    launch(6, 0); launch(6, 1); for (int i = 0; i < 7; i++) G.songx_pat[i][0] = 9; int e0 = edits; G.song_cur = 5; tap(IN_SELECT);
    CK(!strcmp(status_line, "songs full") && edits == e0 && G.song_cur == 5, "all 8 taken: says so, saves nothing");
    dn(IN_PATSONG); tap(IN_SELECT); up(IN_PATSONG); CK(AT(MODE_MUTE, 0, 0), "SELECT while PATTERN/SONG is held: letting go stays");
    tap(IN_PATSONG); CK(AT(MODE_STEP, 1, 0), "a plain PATTERN/SONG tap in PERFORM mode = the song editor"); tap(IN_PATSONG); CK(AT(MODE_MUTE, 0, 0), "and back to PERFORM mode");
    tap(IN_STEP); if (trkvol) tap(IN_STEP); tap(IN_SELECT); CK(audition_on, "SELECT in STEP is still audition"); dn(IN_STEP); tap(IN_SELECT); up(IN_STEP); CK(jumps == 1, "STEP + SELECT is still the jump");
    /* PAINT mode over a view: the mode buttons pick what is coloured, a tap colours the thing under the pad */
    mode = MODE_NOTE; song_edit = false; pm_view = false; back_here(); int pe;
    pm_btn(IN_DRUM); CK(pm_view && mode == MODE_DRUM, "Paint, DRUM = the groups"); pm_btn(IN_DRUM); CK(mode == MODE_UNI, "again = UNIVERSAL");
    pm_btn(IN_PERFORM); CK(mode == MODE_MUTE, "PERFORM = tracks + patterns"); pm_btn(IN_PERFORM); CK(mode == MODE_FADER, "again = FADERS");
    pm_btn(IN_PATSONG); CK(!pm_view, "PATTERN/SONG = the free drawing"); pm_btn(IN_PERFORM); CK(pm_view && mode == MODE_MUTE, "from there PERFORM starts at its first view"); pm_btn(IN_PATSONG); pm_btn(IN_PERFORM); CK(mode == MODE_MUTE, "also when that was the view behind the drawing");
    pm_btn(IN_NOTE); CK(mode == MODE_NOTE, "NOTE"); pm_btn(IN_NOTE); CK(mode == MODE_CHORD, "again = CHORD"); pm_btn(IN_STEP); CK(mode == MODE_STEP && !trkvol && !song_edit, "STEP = the steps");
    pe = edits; view_top = 8; paint_cur = 15; pm_color(16 + 5); CK(G.trk_col[9] == 16 && trk_col_idx(9) == 15 && trk_col_idx(8) == 0 && trk_col_idx(10) == 5 && edits == pe + 1 && !strcmp(status_line, "T10: white"), "STEP: a row = its track, that one only, saved");
    pm_color(16); CK(G.trk_col[9] == 0 && trk_col_idx(9) == 2 && !strcmp(status_line, "T10: default"), "the same colour again = its default");
    paint_cur = 0; pm_color(16); CK(G.trk_col[9] == 1 && trk_col_idx(9) == 0, "red is a colour, not 'default'");
    mode = MODE_MUTE; paint_cur = 4; pm_color(8); CK(G.pat_col[mute_pat_pad(0, 8)] == 5 && pat_col_idx(mute_pat_pad(0, 8)) == 4, "PERFORM, right half = that pattern"); pm_color(48); CK(G.trk_col[mute_pad_index(3, 0)] == 5, "left half = that track");
    mode = MODE_DRUM; dpage = 1; pm_color(5); CK(G.ui_col[UC_GRID + 5] == 5, "DRUM = the group (page 2, second = group 6)");
    mode = MODE_NOTE; pm_color(0); pm_color(1); CK(G.ui_col[UC_ROOT] == 5 && G.ui_col[UC_SCALE] == 0 && G.ui_col[UC_OTHER] == 5 && !strcmp(status_line, "other keys: lime"), "NOTE: roots, the scale's notes, the others"); pm_color(2); CK(G.ui_col[UC_SCALE] == 5, "(the scale)");
    pe = edits; pm_color(63); CK(edits == pe, "a pad with no note: nothing");
    mode = MODE_CHORD; uint8_t sum0 = G.trk_col[25]; pm_color(0); pm_color(3); pm_color(16); pm_color(32); pm_color(48); pm_color(49); pm_color(50);
    CK(G.ui_col[UC_OCT] == 5 && G.ui_col[UC_INV] == 5 && G.ui_col[UC_PIANO] == 5 && G.ui_col[UC_SLOT] == 5 && G.ui_col[UC_MAJ] == 5 && G.ui_col[UC_MIN] == 5 && G.ui_col[UC_DIM] == 5 && G.trk_col[25] == sum0, "CHORD's left half: every part its own");
    pe = edits; pm_color(55); CK(edits == pe, "a chord pad the scale has not: nothing"); pm_color(8 + 16); CK(G.trk_col[25] == 5, "right half: the keyboard's track");
    mode = MODE_FADER; G.fad_n = 3; fad_top = 1; pm_color(16); CK(G.fad_col[2] == 4, "FADERS: that row's fader"); pe = edits; pm_color(32); CK(edits == pe, "the '+ add' row: nothing");
    mode = MODE_UNI; pm_color(7); CK(!usets, "UNIVERSAL: an empty pad has no colour"); uni_pad_t upd = {UT_NOTE, 2, 40, 90, 3, 5}; uni_pad_enc(uent, 7, UL_BASE, upd); uhas = true;
    pm_color(7); CK(uni_pad_of(uent).col == 4 && uni_pad_of(uent).num == 40 && uni_pad_of(uent).ch == 2 && uni_pad_of(uent).off == 3, "that pad's colour, nothing else of it"); pm_color(7); CK(uni_pad_of(uent).col == UNI_COL_GREY, "again = grey");
    { int R = 1, Gn = 1, B = 1; memset(G.ui_col, 0, sizeof G.ui_col); recol(UC_SCALE, &R, &Gn, &B); CK(R == 1 && Gn == 1 && B == 1, "a part nobody coloured looks exactly as before");
      G.ui_col[UC_SCALE] = 1; recol(UC_SCALE, &R, &Gn, &B); CK(R == 2 && !Gn && !B, "a dim part stays dim"); R = 0; Gn = 3; B = 7; recol(UC_SCALE, &R, &Gn, &B); CK(R == 7 && !Gn && !B, "a bright one bright"); recol(-1, &R, &Gn, &B); CK(R == 7, "no part: untouched"); }
    go_back(); CK(mode == MODE_NOTE, "leaving Paint = the view it was opened in");
    mode = MODE_STEP; trkvol = true; back_here(); trkvol = false; pm_btn(IN_NOTE); pm_btn(IN_STEP); pm_btn(IN_NOTE); go_back(); CK(AT(MODE_STEP, 0, 1), "Paint opened over the track faders: back to them, whatever was visited");
    back_here(); trkvol = false; dawm_seen = 1; dawm_enter(); dawm_out(); dawm_seen = 0; trkvol = false;
    /* REC + PLAY: the count-in (120 bpm: a beat = 500 ms); now wraps on the way, as the Fire's clock does every 71 minutes */
    now = 0xFFFFFFFFu - 700000u; uint32_t t0 = now; held[IN_REC] = true; dn(IN_PLAY); up(IN_PLAY); held[IN_REC] = false;
    CK(rec_arm && !playing && count_n == 1 && count_lit && pauses == 1, "REC + PLAY stopped: beat 1 lit, REC on, rewound, not playing yet");
    int seen = 0, flashes = 0, last = 0; bool lit = false, once = true;
    for (; !playing && now - t0 < 5000000u; now += 700) { count_tick(now); if (count_n && count_n != last) { once = once && count_n == last + 1; last = count_n; seen++; } if (count_n && count_lit && !lit) flashes++; lit = count_n && count_lit; }
    CK(seen == 4 && flashes == 4 && once, "four beats, one flash each, in order");
    CK(playing && starts == 1 && started_at == t0 + 2000000u && !count_n && rec_arm, "then it plays, from exactly one bar after the press, REC still on");
    held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; CK(!playing && !count_n, "REC + PLAY while playing just stops, as PLAY did");
    held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; tap(IN_PLAY); CK(!count_n && !playing && starts == 1, "PLAY during the count-in ends it");
    held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; tap(IN_STOP); CK(!count_n && !playing, "STOP during the count-in ends it");
    held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; ext_clock = true; count_tick(now); CK(!count_n && !playing, "a clock from outside ends it");
    held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; CK(!count_n, "no count-in while a clock from outside runs the tempo"); ext_clock = false;
    tap(IN_PLAY); CK(playing && !count_n && starts == 2, "PLAY alone starts at once, REC on or not"); tap(IN_STOP);
    starts = 0; rec_arm = true; now = t0 = 5000; dn(IN_STOP); tap(IN_PLAY); up(IN_STOP); CK(count_n == 1 && count_lit && !playing && !rec_arm, "STOP + PLAY: the same count-in, REC off");
    for (; !playing && now - t0 < 5000000u; now += 700) count_tick(now);
    CK(playing && starts == 1 && started_at == t0 + 2000000u && !rec_arm, "then it plays from exactly one bar later, not recording");
    dn(IN_STOP); CK(!playing, "STOP still stops at once"); held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; up(IN_STOP); CK(count_n && rec_arm, "REC and STOP both held: records"); tap(IN_STOP);
    now = 1000; held[IN_REC] = true; tap(IN_PLAY); held[IN_REC] = false; count_tick(now + 249000); bool l1 = count_lit; count_tick(now + 251000); CK(l1 && !count_lit && count_n == 1, "the square is lit for the first half of its beat");
    count_tick(now + 500000); CK(count_lit && count_n == 2, "and the next one lights on the next beat");
    printf("nav_test: %d passed, %d failed (expected %d)\n", nok, n - nok, EXPECTED);
    return nok != n || n != EXPECTED;
}
'''


def run(src, name):
    with tempfile.TemporaryDirectory() as d:
        c = os.path.join(d, "t.c")
        open(c, "w", encoding="utf-8", newline="\n").write(HEAD + parts(src) + MAIN)
        b = subprocess.run(["gcc", "-O1", "-w", "-I" + HERE, os.path.join(HERE, "ctl.c"), os.path.join(HERE, "paint.c"), os.path.join(HERE, "uni.c"), os.path.join(HERE, "keys.c"), f"-DEXPECTED={EXPECTED}", "-fsanitize=bounds", "-fsanitize-undefined-trap-on-error",
                            "-o", d + "/t", c], capture_output=True, text=True)
        if b.returncode:
            return 2, "does not build: " + b.stderr[:600]
        try:
            r = subprocess.run([d + "/t"], capture_output=True, text=True, timeout=20)
        except subprocess.TimeoutExpired:
            return 1, "hangs"
        return r.returncode, r.stdout


MUT = [
    ("uni_note_next(pm_view ? mode : -1, MODE_MUTE", "uni_note_next(mode, MODE_MUTE"),
    ("case IN_PATSONG: pm_view = false;", "case IN_PATSONG:"),
    ("    pm_view = true;\n", ""),
    ("if (*p == col + 1) { *p = 0; col = -1; } else", ""),
    ("*p = (uint8_t)(col + 1); }", "*p = (uint8_t)col; }"),
    ("        p = &G.ui_col[UC_GRID + n];", "        p = &G.ui_col[UC_GRID + (n & 3)];"),
    ("if (up.col == col) col = UNI_COL_GREY;", ""),
    ("        if (!e) return;                             /* an empty", "        if (!e) e = (const uint8_t *)UC_NAME;       /* an empty"),
    ("        if (n >= G.fad_n) return;", ""),
    ("if (c < 8 && (u = chord_part(r, c)) < 0) return;", "if (c < 8) u = chord_part(r, c);"),
    ("n = kb_note(r, c); if (n < 0) return;", "n = kb_note(r, c);"),
    ("    if (k < 2) k = 2;\n", ""),
    ("    if (u < 0 || !G.ui_col[u]) return;", "    if (u < 0) return;"),
    ("    if (r == 0 && c == 3) return UC_INV;\n", ""),
    ("            else if (fire_held(IN_REC) || fire_held(IN_STOP)) count_begin(now);", "            else if (fire_held(IN_STOP)) count_begin(now);"),
    ("            else if (fire_held(IN_REC) || fire_held(IN_STOP)) count_begin(now);", "            else if (fire_held(IN_REC)) count_begin(now);"),
    ("    if (mode == MODE_STEP) trkvol = back_vol; ", "    if (mode == MODE_STEP) trkvol = trkvol_last; "),
    ("            if (count_n) { count_n = 0; dirty = true; }\n            else if (playing)", "            if (playing)"),
    ("    rec_arm = fire_held(IN_REC); ", "    rec_arm = true; "),
    ("{ count_n = 0; start(count_us); return; }", "{ count_n = 0; start(now); return; }"),
    ("        if (count_n == 4) {", "        if (count_n == 3) {"),
    ("    if (ext_clock) { count_n = 0; dirty = true; }\n    else if", "    if"),
    ("< (int32_t)(2 * step_us())) { count_lit = false;", "< (int32_t)(2 * step_us())) { "),
    ("uni_note_next(mode, drum_last, MODE_DRUM, MODE_UNI)", "MODE_DRUM"),
    ("uni_note_next(mode, perf_last, MODE_MUTE, MODE_FADER)", "MODE_FADER"),
    ("ms_ticks - perform_down_ms < 300", "1"),
    ("    if (m == MODE_DRUM || m == MODE_UNI) drum_last = m;\n", ""),
    ("    if (m == MODE_MUTE || m == MODE_FADER) perf_last = m;\n", ""),
    ("    if (mode == MODE_STEP && !song_edit) trkvol_last = trkvol;", "    if (mode == MODE_STEP) trkvol_last = trkvol;"),
    ("    if (song_edit) return;\n    if (mode == MODE_STEP) trkvol_last", "    if (mode == MODE_STEP) trkvol_last"),
    ("    back_mode = mode; back_vol", "    back_vol"),
    ("    if (mode == MODE_STEP) trkvol = back_vol; ", "    "),
    ("return bar_msgs && tud_midi_mounted(); }", "return false; }"),
    ("return bar_msgs && tud_midi_mounted(); }", "return bar_msgs; }"),
    ("ms_ticks - ps_ms >= PS_HOLD_MS", "0"),
    ("ms_ticks - ps_ms < PS_HOLD_MS", "1"),
    ("if (ps_down && !ps_used && mode != MODE_MUTE && ms", "if (ps_down && !ps_used && ms"),
    ("if (song_edit) go_back(); else song_open();\n    }", "song_open();\n    }"),
    ("            else if (dawm_seen && tud_midi_mounted()) dawm_enter();", "            else if (0) dawm_enter();"),
    ("{ hostm_enter(); hostm_kept = true; }", "{ hostm_enter(); }"),
    ("    go_back();                                      /* v0.51", "    /* v0.51"),
    ("            if (ps_down && !ps_used) {", "            if (ps_down) {"),
    ("{ chain_save(); ps_used = true; }", "{ chain_save(); }"),
    ("queued_pat = -1; chain_song = 0;", "queued_pat = -1;"),
    ("            if (!song_len()) to = s;", "            to = s;"),
    ("        if (to < 0) { G.song_cur = (uint8_t)cur;", "        if (to < 0) {"),
    ("SONG_REP[i] = (uint8_t)(b > 8 ? 8 : b);", "SONG_REP[i] = 1;"),
    ("        G.song_on = false;                          /* (song mode on", "        /* (song mode on"),
    ("if (song_len()) to = chain_song - 1; }", "}"),
]

if __name__ == "__main__":
    rc, out = run(SRC, "as is")
    if rc or "--mut" not in sys.argv:
        print(out.strip()); sys.exit(rc)

    def one(k):
        a, b = MUT[k]
        if SRC.count(a) != 1: return f"NOT APPLIED ({SRC.count(a)}): {a[:70]}"
        r, o = run(SRC.replace(a, b), str(k))
        return "red" if r == 1 else f"{'DOES NOT BUILD' if r == 2 else 'GREEN'}: {a[:70]}"
    with ThreadPoolExecutor(2) as ex: res = list(ex.map(one, range(len(MUT))))
    for r in res:
        if r != "red": print(r)
    print(f"nav_test: {res.count('red')}/{len(MUT)} mutations red"); sys.exit(res.count("red") != len(MUT))
