"""main.c is bare-metal and cannot run on the host, so ctl_test.c proves the RULES and this proves main.c USES them
(each check names the review finding it guards). fire_live_test.py then proves the behaviour on the real Fire.
    python3 wiring_test.py        (any OS; reads main.c next to it)"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "main.c"), encoding="utf-8").read().replace("\r\n", "\n")
EXPECTED = 327
p = f = 0


def check(cond, label):
    global p, f
    if cond:
        p += 1
    else:
        f += 1
        print("  FAIL:", label)


def body(name, src=SRC):
    """The text of a C function `name` (from its signature to the matching close brace), '' if missing."""
    m = re.search(r"^[a-z].*\b" + re.escape(name) + r"\([^;{]*\)\s*\{", src, re.M)
    if not m:
        return ""
    i, depth = m.end() - 1, 0
    for j in range(i, len(src)):
        depth += src[j] == "{"
        depth -= src[j] == "}"
        if depth == 0:
            return src[m.start():j + 1]
    return ""


def code(s):
    """Without comments (a check must not be satisfied by a comment)."""
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", s, flags=re.S)


check(not re.search(r"\blt_on\b|\blt_host\b|\blt_eat\b|lights_on\(|lights_off\(|lights_task|draw_lights_screen|menu_lights_now", code(SRC))
      and '"Pi VU"' not in SRC and '"Start Pi VU"' not in SRC and "lights.c" not in open(os.path.join(HERE, "Makefile")).read()
      and "HC_LEVELS" not in SRC and "HC_LIGHTS" not in SRC,
      "v0.36 the PI VU bars are gone: no state, no task, no menu, no lights.c in the build; 01 / 02 are unknown (v0.51a)")

check("touched_lazy()" in code(body("touched_global")) and "touched_lazy()" in code(body("touched_pattern")),
      "4.1 touched_global / touched_pattern arm the lazy save")
check("ctl_lazy_arm(ms_ticks)" in code(body("touched_lazy")) and "!playing && !ext_playing" in code(body("touched_lazy")),
      "4.1 the lazy save is armed only while stopped")
check("commit_pending()" in code(body("stop")), "4.1 STOP commits what waits")
check("save_lazy_due" in code(body("unsaved")), "4.1 the star shows during the lazy window")
loop = code(body("main"))
check("ctl_lazy_due(save_lazy_due, ms_ticks)" in loop, "4.1 the main loop promotes a due lazy save")
check("save_forced_run = save_force" in code(body("saver_start")), "4.1 a save remembers if it was forced")
check("if (save_forced_run) save_force = true" in code(body("saver_poll")), "4.1 a failed forced save retries forced")
check("if (save_forced_run) save_force = true" in code(body("cancel_save_of")), "4.1 a cancelled forced save re-arms forced")
check(re.search(r"if \(converted\) \{[^}]*save_force = true", code(body("load_state"))) is not None,
      "4.1 the boot format migration saves even with AUTOSAVE off")

hc = code(body("host_cmd"))
check("ctl_host_parse(p, n)" in hc, "4.4 host_cmd uses the tested parser")
check("HC_TEXT" not in code(SRC) and "HC_EFFECT" not in code(SRC) and "HC_SPEED" not in code(SRC), "v0.31r host 03 / 04 / 05 (speed, show, text) are gone")
_p3 = code(body("midi_task"))
check("if (b == 0xF0) { sx_on = true; sx_len = 0; sx_cab = in_cab; }" in code(body("midi_in_byte")) and "if (sx_on && sx_cab == in_cab) {" in code(body("midi_in_byte"))
      and 0 < _p3.find("(pkt[1] == 0xF0 ? pkt[2] == 0x7D : sx_on && sx_cab)") < _p3.find("in_cab = 2;") < _p3.find("if (!hostm) continue;")
      and _p3.find("daw_in_packet(pkt); continue;") < _p3.find("in_cab = 0;") < _p3.find("fader_follow("),
      "v0.52a our commands work on port 3 too, before and outside host mode; bytes of the other port never get into one; the answer goes where it came from")
check("ctl_sysex_payload(sx, sx_len, sizeof sx" in code(body("midi_in_byte")), "the SysEx collector uses ctl_sysex_payload")

check("ctl_idle" not in code(SRC) and "lt_input_ms" not in SRC and "lights_on(" not in loop,
      "v0.31r the idle light start is gone (the owner never wanted the screen saver)")
check("RTC->BKP14R = BUILD_ID" in code(body("crash_record")) and "ci->build = RTC->BKP14R" in code(body("crash_load"))
      and 'BUILD_TAG[] = "ORCBUILD=" BUILD_ID_STR' in SRC, "a crash record names the build that crashed (and the image carries its tag)")

check(re.search(r"mpu_ram_xn\(\);", loop) is not None and "MPU_RASR_XN_Msk" in code(body("mpu_ram_xn"))
      and "MEMFAULTENA" in code(body("mpu_ram_xn")), "v0.17c: main enables the MPU with RAM execute-never + MemManage")
check("snap_take(f)" in code(body("crash_from_fault")) and "snap_take(" in code(body("__stack_chk_fail")),
      "v0.17c: a fault and a stack smash keep the stack snapshot")
check(all(re.search(r"static void __attribute__\(\(noinline\)\) " + n + r"\(", SRC) for n in
          ("render", "host_cmd", "midi_in_byte", "midi_task", "handle_events", "paint", "draw_menu")),
      "v0.17c: main's buffer-owning callees are noinline (so their canaries are checked)")

HW = open(os.path.join(HERE, "fire_hw.c"), encoding="utf-8").read().replace("\r\n", "\n")
tim4 = code(body("tim4_body", HW))                  # v0.29d: TIM4_IRQHandler is a naked entry, the work is in tim4_body
_inner = tim4[tim4.find("{") + 1:tim4.rfind("}")].strip() if "{" in tim4 else ""
_pre = _inner[:_inner.find("canary_watch_arm(out, out2, in, CHAIN);")] if "canary_watch_arm(out, out2, in, CHAIN);" in _inner else _inner
_post = _inner[_inner.find("canary_watch_disarm();"):] if "canary_watch_disarm();" in _inner else _inner
check(_inner.startswith("uint8_t out[CHAIN], out2[CHAIN], in[CHAIN];") and all(w not in _pre for w in ("TIM4->SR", "memset", "SPI2", "led_level"))
      and all(w not in _post for w in ("encoder_step", "SPI2", "ev_push", "in_stable", "memset")),
      "TIM4 arms the canary watchpoint before any of its work and disarms it after all of it (only the slip checks outside)")
_aw = code(body("canary_watch_arm", HW))
check("DWT->FUNCTION0 = 6" in _aw and "w[i] == g" in _aw and "i < 3" in _aw and "__get_MSP" not in _aw,
      "the watchpoint is a data-WRITE watch on the guard word just above the arrays (never a first match from SP)")
check(re.search(r"dbgmon_init\(\);", loop) is not None and "MON_EN" in code(body("dbgmon_init")) and "DebugMonitor_IRQn, 0" in code(body("dbgmon_init")),
      "main enables the debug monitor at priority 0 (it must preempt TIM4)")
check("CRASH_VECTOR(DebugMon_Handler, 7)" in SRC, "DebugMon records a crash (cause 7, watchpoint)")
_he = code(body("handle_events"))
_lr = code(body("live_release"))
check(not re.search(r"surface_on|surf_send|surf_rgb|paint_surface|menu_surface_now|\.sx\b", code(SRC))
      and '"ORC pads"' not in SRC and "live[pad].on = false;" in _lr,
      "v0.36 the ORC pads page (the 0A / 0B pad surface) is gone: no state, no paint, no menu row, no 0C pad messages")


def case_text(label, fn="host_cmd"):
    """One `case LABEL:` of a switch in function fn, up to the next case / default (comments removed)."""
    b = code(body(fn))
    m = re.search(r"case " + re.escape(label) + r":(.*?)(?=\n\s*case \w+:|\n\s*default:)", b, re.S)
    return m.group(1) if m else ""


check("HC_COLORS" not in SRC and "HC_SURFACE" not in SRC, "v0.36 0A / 0B (an older ORC arming the pad surface) do nothing (v0.51a: unknown to the parser)")
# ── v0.20: the menu's structure, knob banks, beat marks ──
_mb = re.search(r"static const mitem_t MENU\[\] = \{(.*?)\n\};", SRC, re.S).group(1)
_items = re.findall(r'\{"([^"]*)",\s*(\d+),\s*(MK_\w+),\s*(\d+|[A-Z_]+),', _mb)
_help = re.search(r"static const char \*const help_pages\[\] = \{(.*?)\n\};", SRC, re.S).group(1)
_pages = re.split(r"/\* page (\d+) \*/", _help)[1:]
_rows = [(name, page) for page, block in zip(_pages[::2], _pages[1::2])
         for name in re.findall(r'"([^"]*)\\0"', block)]
_items += [(n, pg, "MK_INFO", "0") for n, pg in _rows]
_npages = int(re.search(r"#define MENU_PAGES (\d+)", SRC).group(1))
_pmax = int(re.search(r"#define MENU_PAGE_MAX (\d+)", SRC).group(1))
_titles = re.findall(r'"([^"]*)"', re.search(r"MENU_TITLE\[MENU_PAGES\] = \{(.*?)\};", SRC, re.S).group(1))
_parents = [int(x) for x in re.findall(r"\d+", re.search(r"MENU_PARENT\[MENU_PAGES\] = \{(.*?)\};", SRC, re.S).group(1))]
_subs = {int(_n): int(_pg) for _nm, _pg, _kd, _n in _items if _kd == "MK_SUB"}
_count = {}
for _nm, _pg, _kd, _n in _items:
    _count[int(_pg)] = _count.get(int(_pg), 0) + 1
check(len(_titles) == _npages and len(_parents) == _npages and all(len(t) <= 10 for t in _titles),
      "every menu page has a title (<= 10 chars) and a parent")
check(sorted(_subs) == list(range(1, _npages))
      and all(_parents[pg] == par for pg, par in _subs.items()),
      "every page is opened by exactly one item, and BROWSER goes back to the page that holds it")
check(("Note Map", "0", "MK_SUB", "1") in _items
      and [nm for nm, pg, _, _ in _items if pg == "1"] == ["Root Note", "Map Chromatic", "Map Major"],
      "Note Map opens from BROWSER with the root first and both mapping actions")
check(all(c <= _pmax for c in _count.values()) and all(len(_nm) <= 19 for _nm, _pg, _kd, _n in _items if _kd == "MK_INFO"),
      "no page holds more than MENU_PAGE_MAX items; every shortcut line fits beside the scroll bar (<= 19)")
# (menu_count / menu_it carry a comment before their brace, which body() can't find: read that stretch of source)
_menu_fns = code(SRC[SRC.index("static int menu_count(void)"):SRC.index("static void menu_value(")])
check(len(_rows) == 101 and "MK_INFO" not in _mb and list(map(int, _pages[::2])) == list(range(6, 16))
      and all(block.rstrip().endswith(',') for block in _pages[1::2])
      and "for (const char *p = help_page(menu_grp); *p; p += strlen(p) + 1) n++;" in _menu_fns
      and "if (i-- == 0) { info_it.name = p; info_it.grp = menu_grp; return &info_it; }" in _menu_fns,
      "all 101 shortcut lines are counted and read from the correct page")
check("if (row_clear_ok() && fire_encoder_pending()) held_row_turned = true;" in _he
      and "if (!is_cc(held_row_t)) trk_level_set(held_row_t, trk_level(held_row_t) + d);" in _he,
      "row + SELECT scales the track without a mute on release, except CC tracks")
check("if (row_knob4 == ROW_IDLE) row_knob4 = fire_held(IN_SHIFT) ? ROW_TYPE : ROW_SHIFT;" in _he
      and "row_knob4 = ROW_IDLE; row_delta = 0;" in _he
      and 0 <= _he.find("if (row_knob4 == ROW_SHIFT)") < _he.find("row_nudge(CURPAT, t, v);")
      < _he.find("if (!fire_held(IN_SHIFT) || is_mel(t) || (v > 0) == is_cc(t))") < _he.find("G.cc_trk[t >> 3] ^=")
      and "undo_begin(p, false);" in code(body("row_nudge")) and "edited_pattern(p);" in code(body("row_nudge")),
      "row knob 4 shifts steps with undo, only SHIFT at the first turn allows note/CC changes")
_grid = code(body("handle_events"))
check("G.key_root = (uint8_t)((key_root()" not in _grid and "int b = kb_base() + (idx == IN_GRID_R ? 12 : -12);" in _grid,
      "v0.44 NOTE: GRID = an octave; SHIFT + GRID no longer moves the key (the key is CHORD mode's piano)")
check('slot_clr = -1; status_brief("slot cleared");' in _grid and 'status_brief("hold = clear"); continue;' in _grid,
      "v0.40e CHORD: 'slot cleared' is a brief message (it goes by itself), not a status line that stays")
_ud = code(body("undo_do"))
check('status_brief(undo_big ? "undo: too big" : "no undo"); return false;' in _ud and "status_brief(undo_msg);" in _ud
      and "cat(status_line" not in _ud,
      "v0.40g: 'undo P3' / 'redo P3' / 'no undo' are brief messages (they go by themselves), not a status line that stays")
_rc = code(body("row_clear"))
check(0 <= _rc.find("undo_begin(p, false);") < _rc.find("for (int s = 0; s < ST_MAXSTEPS; s++) if (steps_get(p, t, s) & 3) steps_set(p, t, s, 0, 0);") < _rc.find("edited_pattern(p);")
      and "if (held_notes[t].n) { play_release(&held_notes[t], &OUT); batch_flush(); }" in _rc and "status_brief(msg);" in _rc,
      "v0.40f row clear: every step of the track (all 128, not just its length) goes as ONE undoable edit, a tied note let go, a brief message")
check(re.search(r"case IN_ALT:\s*if \(row_clear_ok\(\)\) \{ row_clear\(CURPAT, held_row_t\); held_row_turned = true; \}\s*dirty = true; break;", _grid) is not None
      and "static bool row_clear_ok(void) { return held_row >= 0 && mode == MODE_STEP && !song_edit && !trkvol && !picker_on() && !roll_shown(); }" in SRC,
      "v0.40f: a row button held over STEP's steps + ALT clears that track (letting the row go is then not a mute tap); nowhere else")
check("led_set(LED_ALT_Y, fire_held(IN_ALT) ? 7 : row_clear_ok() ? (((ms_ticks / 300) & 1) ? 7 : 1) : 1);" in code(body("paint")),
      "v0.40f: ALT blinks while a row button is held where ALT would clear it")
_ev = code(body("handle_events"))
check(re.search(r"case IN_KNOBMODE:\s*if \(held_t >= 0 && held_row < 0\) \{ knob_page \^= 1; ctl_hold_turned\(&hold\); \}\s*else \{ roll_key = true; roll_key_used = false;", _ev) is not None,
      "KNOB MODE: a held step flips its knob page (and counts as an edit, so releasing keeps the step); otherwise it is the roller key")
check("int kc = kctx(), b = *kc_bank(kc) & 3, f = kb_fn(kc, b, k);" in _ev and "uint8_t ch = (uint8_t)(kb_chan(kc, b, k) - 1);" in _ev
      and "midi_send3((uint8_t)(0xB0 | ch), (uint8_t)f" in _ev,
      "the free knobs send what their SECTION's bank says (CC + channel from kb_fn / kb_chan)")
_kf = code(body("kb_fn"))
check("return (k & 3) == 0 ? KB_SWING : 16 + (k & 3);" in _kf and "return 16 + 4 * (b & 3) + (k & 3);" in _kf,
      "bank 1 out of the box = the old knobs (swing, CC 17-19); banks 2-4 = CC 20-31")
check(code(body("load_state")).count("g_fix();") == 1 and re.search(r"if \(h\.len\) \{ g_fix\(\); edited_global\(\); dirty = true; \}", code(body("host_cmd"))) is not None,
      "v0.51a settings from a save and from a host (16) go through the same range checks, and a write is saved and shown")
check("if (ctl_set_ok((unsigned)h.arg + i / 2)) ((uint8_t *)&G)" in code(body("host_cmd")), "16 writes only the bytes ctl_set_ok allows")
check(all(x in code(body("g_fix")) for x in ("G.uni_page &= UNI_PAGES - 1", "G.knob_bank &= 3", "G.kbx_bank[i] &= 3", "G.fad_n = MAXFADERS", "G.bpm = 120", "G.cur_pat %= PATTERNS")),
      "g_fix covers what indexes an array or times the clock")
check("G.mark_off = 1;" in code(body("set_defaults")), "a new Fire starts without beat marks (v0.51a)")
check("!G.mark_off && (G.mark_space == 1 ? s % 16 == 0 : s % 4 == 0)" in code(body("paint")),
      "beat / bar marks follow Display: off, every beat / every bar / both")
_ls = code(body("load_state"))

# ── 2026-10-15: drum groups on the MPC's panel pads (the owner's JJOS2XL map, CC on ch 14) ──
check(not re.search(r"\bmpcrem\b|MPCREM|MPC_PANEL_CH|paint_mpcrem|\bMR_(NONE|NOTE|CC)\b", code(SRC)) and "grid_mpc" not in code(SRC) and "MPC_PAD_CC" not in code(SRC)
      and "G.grid_layout[g] = 0;" in code(body("g_fix")),
      "v0.29b: the groups' MPC-pads map is gone; an old saved map loads as notes; v0.40 the MPC remote is gone too (his map = a UNIVERSAL page)")
check(re.search(r"if \(live\[pad\]\.cc\) \{\s*live\[pad\]\.cc = false;\s*midi_send3\(\(uint8_t\)\(0xB0 \| live\[pad\]\.chan\), live\[pad\]\.note, live\[pad\]\.off\);", _lr) is not None,
      "MPC remote: a CC pad's release sends the same CC = its off value (the MPC's 0; v0.31: a UNIVERSAL CC hold pad's own), not a note off")

# ── 2026-10-19: several row buttons at once; PATTERN/SONG taps ──
check("int m = ctl_row_press(&held_row, &turned, &row_consumed, row);" in _ev
      and "ctl_row_release(&held_row, &turned, &row_consumed, row)" in _ev
      and "if (m >= 0) { if (fire_held(IN_SHIFT)) solo_to(solo_next() ^ (1u << row_trk[m])); else mute_flip(row_trk[m]); }" in _ev
      and "if (fire_held(IN_SHIFT)) solo_to(solo_next() ^ (1u << row_trk[row])); else mute_flip(row_trk[row]);" in _ev
      and "toggle_mute(held_row_t)" not in _ev and "toggle_mute(row_trk" not in _ev,
      "row buttons: the mute tap goes through ctl_row_press / ctl_row_release (several rows can be down at once; a row another lands on mutes then); v0.40 SHIFT + tap = solo, a plain tap = mute_flip (the timing)")
check("if (held_row >= 0) for (int k = 0; k < 4; k++) if (fire_knob_pending(k)) held_row_turned = true;" in _ev
      and 0 <= _ev.find("fire_knob_pending(k)") < _ev.find("fire_event()")
      and "int fire_knob_pending(int k) { return knob_out[k] + rin_turn_pending(&rin, k); }" in open(os.path.join(HERE, "fire_hw.c"), encoding="utf-8").read().replace("\r\n", "\n"),
      "v0.29c: a knob turn pending while a row is held counts as 'turned' BEFORE the events (a release right after a turn no longer mutes)")
# ---- v0.49a (public issue 6): a long hold is a look, not a tap ----
check("if (held_row >= 0 && ctl_held_long(held_row_ms, ms_ticks)) held_row_turned = true;" in _ev
      and "ctl_hold_age(&hold, ms_ticks);" in _ev
      and 0 <= _ev.find("ctl_hold_age(&hold, ms_ticks);") < _ev.find("fire_event()"),
      "v0.49a a row / step held CTL_TAP_MS counts as turned BEFORE the events (its release no longer mutes / erases)")
check("held_row_turned = turned; held_row_ms = ms_ticks;" in _ev
      and "held_row_turned = false; held_row_ms = ms_ticks; }" in _ev
      and "hold.e[hi].at = ms_ticks;" in _ev,
      "v0.49a every row press (STEP rows, FADER rows) and step press stamps its time")
check("row_consumed = 0;" in code(body("set_mode")),
      "row buttons: changing mode forgets a pending chord (a stale 'consumed' bit would swallow the next tap)")
_ps = _ev[_ev.find("case IN_PATSONG:"):_ev.find("case IN_STEP:")]
check("G.song_on = !G.song_on;" in _ps and "} else if (mode == MODE_MUTE || host_here()) { ps_down = true; ps_used = false; ps_ms = ms_ticks; }" in _ps
      and re.search(r"else if \(!song_edit\) song_open\(\);\s*"
                    r"else if \(dawm_seen && tud_midi_mounted\(\)\) dawm_enter\(\);\s*else go_back\(\);", _ps) is not None
      and re.search(r"if \(!down && idx == IN_PATSONG\) \{[^\n]*\n\s*if \(ps_down && !ps_used\) \{\s*if \(host_here\(\) && ms_ticks - ps_ms < PS_HOLD_MS\) \{ hostm_enter\(\); hostm_kept = true; \}[^\n]*\n\s*else if \(mode == MODE_MUTE\) song_open\(\);", _ev) is not None
      and 0 < _ev.find("if (ps_down && !ps_used && mode != MODE_MUTE && ms_ticks - ps_ms >= PS_HOLD_MS)") < _ev.find("fire_event()")
      and "{ return bar_msgs && tud_midi_mounted(); }" in code(SRC)
      and "map_on" not in code(SRC) and "map_latch" not in code(SRC),
      "v0.51 PATTERN/SONG (the owner): the song editor, again = DAW mode when connected, else back; v0.51b with a host there a tap = host mode, held = the song editor; held + patterns in PERFORM mode = a chain; SHIFT + it = song mode (run for real in nav_test.py)")
_akl = code(body("akai_events")); _dwe = code(body("dawm_events"))
check("|| (e == (IN_PATSONG | 0x80) && !fire_held(IN_SHIFT) && !fire_held(IN_ALT))) { hostm_leave(\"host off\"); return; }" in _akl
      and _akl.find("if (!flm) {") < _akl.find("IN_PATSONG") < _akl.find("hm_fl_input(e, m)")
      and "|| e == (IN_PATSONG | 0x80)) { dawm_leave(); return; }" in _dwe,
      "v0.51 a plain PATTERN/SONG press leaves host mode (never sent; SHIFT / ALT + it are the host's; not in FL Studio mode) and DAW mode")
check(all(0 <= code(body(f)).find("back_here();") < code(body(f)).find("song_edit = false;") for f in ("hostm_enter", "dawm_enter"))
      and code(body("hostm_leave")).find("go_back();") > code(body("hostm_leave")).find("hostm = false;") >= 0
      and 0 < code(body("hostm_leave")).find("go_back();") < code(body("hostm_leave")).find("cat(status_line, why);"),
      "v0.51 host and DAW mode note the view they were entered from (before the song editor is closed) and go back to it")

check("if (view_top != bank_view(G.knob_bank)) { G.bank_view[G.knob_bank & 3] = (uint8_t)(1 + view_top); touched_global(); }" in code(body("scroll_tracks"))
      and "if (kctx() == KC_STEP && mode != MODE_FADER) bank_view_apply();" in _ev and "bank_view_apply();" in code(body("main"))
      and "BANK_VIEW_DEF[4] = {0, 4, DTRACKS + XTRACKS, DTRACKS + XTRACKS + 4};" in SRC
      and "static void bank_view_apply(void) { view_top = bank_view(G.knob_bank); dirty = true; }" in SRC,
      "v0.47 STEP's 4 knob banks are track bookmarks: KNOB MODE goes to the bank's tracks (T1 / T5 / M1 / M5 to start), scrolling moves the bank's bookmark (saved), boot shows the current bank's")
# ── v0.23: per-track volume (the STEP faders) ──
_stp = code(_ev)[code(_ev).find("case IN_STEP:"):]
check(0 <= _stp.find("if (mode == MODE_STEP && song_edit) { song_edit = false; trkvol = false; step_used = true; dirty = true; break; }")
      < _stp.find("step_used = !(mode == MODE_STEP && !song_edit && !picker_on());"),
      "STEP in the song editor (which is STEP mode too) leaves it for the steps, and the release does not flip the faders (v0.49c, public issue 7: STEP was dead there)")
check("int svel = ctl_step_vel(LEVEL_VEL[lv], v.vel);" in SRC and "ctl_trk_vel(svel, trk_level(t))" in SRC and "ch, *lock_cc_p(t), tvel, &held_notes[t]" in SRC
      and "ratq[q].vel = tvel;" in SRC and "ratq[q].vel = LEVEL_VEL[lv]" not in SRC,
      "track volume: the track's level scales the velocity of its steps AND of its ratchets")
check("if (step_down && !step_used && mode == MODE_STEP && !song_edit && !picker_on()) { trkvol = !trkvol; hold_clear(); }" in _ev
      and "step_used = !(mode == MODE_STEP && !song_edit && !picker_on());" in _ev and "if (step_used) set_mode(MODE_STEP);" in _ev,
      "STEP tapped again (on the steps, no editor / surface / picker) flips the track volume faders on release (v0.47); from any other mode it goes to the steps at once")
check("else if (step_mod()) { scroll_tracks(d * VIEW_ROWS); step_used = true; }" in _ev
      and re.search(r"case IN_SELECT:\s*if \(pick_on\) \{[^}]*\}\s*else if \(mode == MODE_MUTE\) \{ chain_save\(\); ps_used = true; \}\s*else if \(step_mod\(\) && mode != MODE_FADER\) \{ jump_tracks\(\); step_used = true; \}\s*else if \(mode == MODE_STEP", code(_ev)) is not None
      and "static bool step_mod(void) { return step_down && fire_held(IN_STEP); }" in SRC
      and "view_top = view_top < DTRACKS + XTRACKS ? DTRACKS + XTRACKS : 0;" in code(body("jump_tracks"))
      and _ev.find("else if (step_mod())") < _ev.find("int b = BPM + d * (fire_held(IN_ALT) ? 10 : 1);"),
      "v0.47 (a tester, via the owner): hold STEP + turn SELECT = 4 tracks a click; + push SELECT = jump T1 <-> M1; either one keeps the release from flipping the view")
check("trk_level_set(vtrack(view_top + pad / 16), ctl_trk_pad_level(pad % 16))" in _ev
      and "trk_level_set(vtrack(view_top + k), trk_level(vtrack(view_top + k)) + v)" in _ev,
      "track volume: a pad tap and the knobs set the level of the track on that row")
check("{ song_edit = false; trkvol = false; }" in code(body("set_mode")),   # (v0.49b: STEP brings them back, check above)
      "track volume: any other mode button leaves the faders")

# ── 2026-10-19: fader pads: bright up to a dim TIP pad at the level, dark above ──
_pf, _pt = code(body("paint_faders")), code(body("paint_trkvol"))
check("int pst = ctl_fader_pad(c, s.val[f]);" in _pf and "else if (pst == 1) { R = rgb[0] ? 1 : 0;" in _pf
      and "int R, Gn, B, pst = ctl_fader_pad(c, tl);" in _pt and "else if (pst == 1) { R = rgb[0] ? 1 : 0;" in _pt
      and "else { R = Gn = B = 0; }" in _pt and "c == PAGE - 1" not in _pf + _pt and "lit" not in _pf.replace("lit_", "") + _pt.replace("lit_", ""),
      "fader pads (PERFORM faders and the track volume faders): bright up to the level's tip pad, the tip dim, dark above (ctl_fader_pad)")
# ── v0.24: tap tempo = ALT + STEP ──
_tt = code(body("tap_tempo"))
_stp = _ev[_ev.find("case IN_STEP:"):_ev.find("case IN_NOTE:")]
check("if (fire_held(IN_ALT)) { tap_tempo(); break; }" in _stp
      and _stp.find("tap_tempo()") < _stp.find("step_down = true;")
      and "if (ext_clock) return;" in _tt and "int b = ctl_tap(&tap_state, ms_ticks);" in _tt
      and "BPM = (uint16_t)b;" in _tt and "pop_kind = 1;" in _tt,
      "tap tempo: ALT + STEP (before the plain-STEP handling) feeds ms_ticks to ctl_tap, sets BPM, shows the big number, and does nothing under an external clock")
# ── v0.26: the Memory page (how many steps fit) ──
_mv = code(body("menu_value"))
check("case MK_ROOM:" in _mv and "steps_room()" in _mv and "room / ST_DRUM_SIZE" in _mv and "room / ST_MEL_SIZE" in _mv
      and "m->kind == MK_INFO || m->kind == MK_ROOM" in SRC and sum(k == "MK_ROOM" for _, _, k, _ in _items) == 3
      and '{"Memory",      0, MK_SUB,    16, 0, {0}}' in SRC,
      "Memory page: the top menu opens it, its 3 rows read steps_room() (drum 3 bytes, melodic 6), and SELECT on them changes nothing")
# ── v0.35: BROWSER > About (version + the crash on record, for a tester's photo) ──
_about = [(_nm, _n) for _nm, _pg, _kd, _n in _items if _kd == "MK_ABOUT"]
check('{"About",       0, MK_SUB,    17, 0, {0}}' in SRC and all(_pg == "17" for _nm, _pg, _kd, _n in _items if _kd == "MK_ABOUT")
      and sorted(_n for _nm, _n in _about) == sorted(["ABOUT_VERSION", "ABOUT_BUILD", "ABOUT_CAUSE", "ABOUT_STAGE", "ABOUT_TOTAL",
                                                      "ABOUT_UPTIME", "ABOUT_PC", "ABOUT_LR", "ABOUT_MISREADS"])
      and _titles[17] == "About" and _parents[17] == 0,
      "About page: the top menu opens page 17, which holds exactly one row per ABOUT_* value; BROWSER goes back to the top")
check([_n for _nm, _n in _about][:6] == ["ABOUT_VERSION", "ABOUT_BUILD", "ABOUT_CAUSE", "ABOUT_STAGE", "ABOUT_PC", "ABOUT_LR"],
      "About page v0.35b: the first screenful (6 rows) = version, build, cause, stage, PC, LR: one photo is a whole crash report")
check("case MK_ABOUT:" in _mv
      and "crash_about_value(m->n, &crash_boot, t4_note.magic == T4_NOTE_MAGIC ? t4_note.count : 0u, FW_VERSION, BUILD_ID, o);" in _mv
      and "m->kind == MK_INFO || m->kind == MK_ROOM || m->kind == MK_ABOUT) return;" in SRC
      and re.search(r'#define FW_VERSION "v\d+\.\d+[a-z]?"', SRC) is not None
      and "crash_load(&crash_boot);" in SRC,
      "About rows: the boot-time crash record (crash_load), the live misread note, FW_VERSION + BUILD_ID; SELECT changes nothing")
# ── 2026-10-23: real-time bytes go out as CIN 0xF packets (a hardware USB host dropped CIN 0x5) ──
_ms1 = code(body("midi_send1"))
check("const uint8_t pkt[4] = {0x0F, a, 0, 0};" in _ms1 and "tud_midi_packet_write(pkt);" in _ms1
      and "stream_write" not in _ms1,
      "clock / start / stop: one USB-MIDI packet with CIN 0xF (single byte), never stream_write (CIN 0x5)")
# ── v0.28: pad release hold-off (drum pads retriggered: a flicker as a hit lands = note-off + a fresh note-on) ──
_pu = code(body("pads_up_due"))
check(0 < _he.find("pads_up_due();") < _he.find("while ((e = fire_event()) >= 0)")
      and re.search(r"if \(pad >= 0 && \(up_wait >> pad & 1\)\) \{\s*if \(down\) up_wait &= ~\(\(uint64_t\)1 << pad\);\s*else up_ms\[pad\] = ms_ticks;\s*continue;\s*\}", _he) is not None
      and _he.find("(up_wait >> pad & 1)") < _he.find("overlay_event(idx, pad)"),
      "hold-off: a pad back down inside its hold-off is the same hit (nothing sent, never reaches the menu / lights); due releases run every pass")
check(re.search(r"if \(pad >= 0 && !down && live\[pad\]\.on\) \{[^}]*if \(pad_hold_ms\(\)\) \{ up_wait \|= \(uint64_t\)1 << pad; up_ms\[pad\] = ms_ticks; \}\s*else live_release\(pad\);", _he) is not None
      and "ms_ticks - up_ms[pad] >= pad_hold_ms()" in _pu and "live_release(pad);" in _pu and "if (!live[pad].on) return;" in _lr,
      "hold-off: a live pad's release waits PAD_HOLD_MS (off = at once), then live_release ends exactly that note")
check("static const uint8_t PAD_HOLD_MS[6] = {0, 10, 20, 30, 40, 60};" in SRC and "#define PAD_HOLD_DEFAULT 2" in SRC
      and '{"Pad release", 2, MK_ENUM,   6, &G.pad_hold, .names = NM_PADHOLD}' in SRC
      and "if (!G.pad_hold_v28) { G.pad_hold = PAD_HOLD_DEFAULT; G.pad_hold_v28 = 1; }" in loop,
      "hold-off: BROWSER > Playing > Pad release, 20 ms by default (also for a save from before it)")
# ── v0.40: DRUM pressed again = MUTE mode (was the MPC remote, v0.28-v0.39) ──
_dr = _ev[_ev.find("case IN_DRUM:"):_ev.find("case IN_REC:")]
check(re.search(r"if \(fire_held\(IN_SHIFT\)\) tap_tempo\(\);\s*else set_mode\(uni_note_next\(mode, drum_last, MODE_DRUM, MODE_UNI\)\);", code(_dr)) is not None
      and code(_dr).count("tap_tempo()") == 1
      and "if (m != MODE_MUTE) mom_v = 0;" in code(body("set_mode")),
      "v0.48 SHIFT + DRUM (the printed TAP) = a tap-tempo tap; v0.51 DRUM again = UNIVERSAL; v0.41 leaving MUTE lets go of a held track")
check("mode == MODE_DRUM && (fire_held(IN_ALT) || pick_on) && k < 2" in _ev
      and 0 <= code(body("paint")).find("else if (mode == MODE_MUTE) paint_mute();") < code(body("paint")).find("else if (mode == MODE_DRUM) paint_drums();"),
      "v0.40 MUTE mode paints its own pads; the group-edit knobs only act in DRUM mode")
check("if (live[q].on && !live[q].cc && live[q].chan == live[pad].chan" in _lr
      and "&& (live[q].note == ns[i] || live[q].n2 == ns[i] + 1 || live[q].n3 == ns[i] + 1 || live[q].n4 == ns[i] + 1)) other = true;" in _lr
      and "if (!other) midi_send3((uint8_t)(0x80 | live[pad].chan), (uint8_t)ns[i], 0);" in _lr
      and "int ns[4] = {live[pad].note, live[pad].n2 - 1, live[pad].n3 - 1, live[pad].n4 - 1};" in _lr and "if (ns[i] < 0) continue;" in _lr
      and "for (int i = 0; i < 4; i++) {" in _lr,
      "review fix: a held CC pad never blocks a note-off of the same number; v0.40 a chord pad ends all 3 notes, each only if no other held pad still sounds it")
# ── v0.29: 32 tracks, CC tracks, undo, the roller ──
_ps = code(body("play_step")) + code(body("play_track"))
_vt = [m.start() for m in re.finditer(r"view_top \+ ", code(SRC))]
check(len(_vt) >= 9 and all(code(SRC)[i - 7:i] == "vtrack(" for i in _vt),
      "32 tracks: every display row -> track goes through vtrack (T1-T16, T17-T24, M1-M8)")
check("if (is_cc(t)) {" in _ps and "out_cc(ch, tnote(t), v.lock ? (uint8_t)(v.lock - 1) : (uint8_t)svel);" in _ps
      and _ps.find("int svel = ctl_step_vel(") < _ps.find("if (is_cc(t)) {") < _ps.find("play_step_notes("),
      "a CC track's step sends CC <its note> = the step's lock value, else its velocity (v0.40: its own, else its level's; no note)")
check("if (!is_cc(i) && tnote(i) == note && tchan(i) == chan1 &&" in code(body("drum_track_for"))
      and "int t = drum_track_for(note, chan1);" in code(body("record_hit"))
      and "if (!is_cc(i) && track_unused(i)) t = i;" in code(body("record_hit")),
      "recorded drum hits go to note tracks (T1-T24), never to a CC track")
check("G.cc_trk[i] &= (uint8_t)(i == 2 ? 0x00 : 0xFF)" in code(body("g_fix")),
      "a saved CC bit on a melodic track (16-23) is cleared at boot")
check("lights_hit" not in code(SRC) and not os.path.exists(os.path.join(HERE, "lights.c")), "v0.31r the TRACKS show and the effects are gone from lights.c and play_step")
check(code(body("edited_pattern")).find("undo_edited(p);") >= 0 and code(body("touched_pattern")).find("undo_edited(p);") >= 0,
      "undo: every pattern change (an edit, a recorded hit) can turn the gesture's snapshot into the undo point")
_rs = code(body("record_step"))
check("undo_begin(P, true);" in _rs and _rs.find("undo_begin(P, true);") < _rs.find("steps_write(")
      and re.search(r"undo_begin\(CURPAT, false\);\s*if \(fire_held\(IN_ALT\)\) \{\s*steps_len\[CURPAT\]\[t\]", _ev) is not None
      and 0 <= code(body("pattern_step")).find("undo_begin(to, false);") < code(body("pattern_step")).find("steps_copy_pattern("),
      "undo: a snapshot is taken before a step-pad gesture, a REC take and a pattern copy (the pattern copied into)")
check("undo_open = false;" in _ev[_ev.rfind("undo_open && held_pad < 0"):],
      "undo: a gesture ends when no step pad is held and no REC take is running")
check(re.search(r"case IN_REC:\s*if \(fire_held\(IN_SHIFT\)\) \{ undo_do\(\); break; \}\s*rec_arm = !rec_arm;", _ev) is not None,
      "undo: SHIFT + REC = undo / redo; a plain REC still arms recording")
_ud = code(body("undo_do"))
check(0 <= _ud.find("undo_take(p, spare)") < _ud.find("cancel_save_of(KIND_PAT(p))") < _ud.find("steps_record_load(p,") < _ud.find("edited_pattern(p);")
      and "undo_open = false;" in _ud[:_ud.find("undo_take(")],
      "undo: keeps the redo, cancels a save of that pattern, THEN restores it, then saves it; a REC take running ends")
check("if (undo_gok) { undo_cur ^= 1; undo_pat = p; }" in code(body("undo_edited")) and "if (undo_open && undo_gpat == p) { if (rec) undo_rec = true; return; }" in code(body("undo_begin")),
      "undo: only a snapshot that fitted becomes the undo point; one gesture = one snapshot")
check("uint32_t gp = roll_g(t, g);" in _ps and "steps_read(CURPAT, t, track_pos(t, gp), &v)" in _ps and "gp / (uint32_t)tlen(pattern, t)" in _ps
      and "int nr = ctl_roll_hits(roll_c1[t] - 1);" in _ps and "if (!nr) nr = step_ratchet(v.b);" in _ps,
      "roller: each track plays its roll position (steps + conditions) and a 1/32-1/64 roll forces its hits; the real step counter is untouched")
check("track_pos(t, roll_g(t, last))" in code(body("paint")) and "track_pos(t, roll_g(t, last))" in code(body("render")),
      "roller: the playhead (pads + screen) shows where a rolling track really is")
check("if (roll_pads >> pad & 1) roll_release(pad); else live_release(pad);" in code(body("pads_up_due"))
      and re.search(r"if \(pad >= 0 && !down && \(roll_pads >> pad & 1\)\) \{\s*if \(pad_hold_ms\(\)\) \{ up_wait", _ev) is not None,
      "roller: a roller pad's release waits out the same hold-off as a live pad (a flicker doesn't restart the roll)")
check("if (pad >= 0 && down && (roll_ready() || (roll_pads && roll_shown()))) { roll_press(pad); continue; }" in _ev
      and _ev.find("roll_shown()))) { roll_press") < _ev.find("if (pad >= 0 && picker_on())"),
      "roller: with KNOB MODE held, a pad press is a roller pad")
check("if (c >= 0 && !roll_c1[t]) roll_at[t] = roll_anchor();" in code(body("roll_update"))
      and "return (playing && pending >= 0) ? (uint32_t)pending : gstep;" in code(body("roll_anchor")),
      "roller: a roll starts at the next step to sound (a swung step still due counts); a new length keeps the start")
check("memset(roll_at, 0, sizeof roll_at)" in code(body("stop")) and "memset(roll_at, 0, sizeof roll_at)" in code(body("midi_in_byte")),
      "roller: a rewind (STOP, an external START) restarts a held roll from the top")
check("if (!down && idx == IN_KNOBMODE && roll_key) {" in _ev and "if (roll_key_used) {}" in _ev
      and "else { uint8_t *kb = kc_bank(kctx()); *kb = (uint8_t)((*kb + 1) & 3);" in _ev,
      "KNOB MODE let go: a tap without a roller pad steps the knob bank (of the section the pads are in)")
check("return mode == MODE_NOTE || mode == MODE_CHORD ? KC_NOTE : mode == MODE_DRUM || mode == MODE_MUTE ? KC_DRUM : KC_STEP;" in code(body("kctx"))
      and "menu_kc = c < 0 ? 0 : c > KC_DRUM ? KC_DRUM : c;" in code(SRC)
      and "int kb = (mode == MODE_UNI ? G.uni_bank : *kc_bank(kctx())) & 3;" in code(body("paint")) and "menu_kc = kctx();" in code(body("overlay_event")),
      "knob banks per section: STEP / NOTE (+ CHORD) / DRUM (+ MUTE); the lights and BROWSER > Knobs follow the section the pads are in (v0.40: no MPC section)")
check("kc_init_copies();" in code(body("main")) and "if (G.kbx_init) return;" in code(body("kc_init_copies"))
      and "memcpy(G.kbx_fn[c], G.kb_fn, sizeof G.kb_fn);" in code(body("kc_init_copies")),
      "an older save: NOTE / DRUM / MPC banks start as copies of the STEP banks (nothing changes until edited)")
_dp = code(SRC)[code(SRC).find("if (mode == MODE_DRUM && fire_held(IN_ALT)) { grid_sel = grid_at(c); pick_on = true;"):code(SRC).find("if (rec_arm) record_hit(note, (uint8_t)(ch + 1), lv, grid_lvl(g) ? vel : 0, now);")]
check("if (grid_lvl(g)) {" in _dp and "vel = level16_vel(grid_padnum(r, c));" in _dp
      and "grid_lvl(g) ? lv16_note :" in code(body("grid_note")) and "return (uint8_t)(((p + 1) * 127 + 8) / 16);" in code(body("level16_vel")),
      "16 levels: every pad of the group plays the chosen note, at the pad's velocity (pad 1 = 8 .. pad 16 = 127)")
check("} else { last_g = g; last_note = note; }" in _dp and "int g = last_g, n = last_note;" in code(body("lv16_toggle"))
      and "lv16_on = true; lv16_g = g; lv16_note = (uint8_t)n;" in code(body("lv16_toggle")),
      "16 levels takes the LAST PAD HIT in DRUM mode (its group and note), not the group's first note")
check(re.search(r"if \(row == 0 && mode == MODE_DRUM\) \{\s*if \(down\) lv16_toggle\(\);\s*continue;", _ev) is not None
      and 0 <= _ev.find("if (row == 0 && mode == MODE_DRUM") < _ev.find("int m = ctl_row_press("),
      "DRUM mode's top row button toggles 16 levels (instead of muting a track you can't see there)")
check(0 <= _ev.find("if (row == 0 && mode == MODE_DRUM)") < _ev.find("if (row >= 0 && (mode == MODE_NOTE || mode == MODE_DRUM || mode == MODE_CHORD)) continue;") < _ev.find("int m = ctl_row_press("),
      "v0.40 the row buttons do nothing in NOTE mode and DRUM mode's rows 2-4 (no mute you cannot see)")
check("return lv16_on && g == lv16_g;" in code(body("grid_lvl")) and "led_set(LED_ROW_G[0], lv16_on ? 7 : 1);" in code(body("paint_drums")),
      "16 levels: only that group; the button lights while it is on")
check("lv = vel < 80 ? LV_SOFT : vel < 114 ? LV_NORMAL : LV_ACCENT;" in _dp,
      "16 levels: a recorded hit lands at the nearest step level")
check("mode == MODE_DRUM && (fire_held(IN_ALT) || pick_on) && k < 2" in _ev and "grid_layout[g] = v" not in _ev,
      "group edit: knob 1 channel, knob 2 pad 1's note, nothing else (no map knob)")
check("if (undo_open && held_pad < 0 && held_row < 0 && !(undo_rec && rec_arm && (playing || ext_playing))) undo_open = false;" in _ev
      and "undo_begin(P, true);" in code(body("record_step")),
      "review fix: only a REC take that recorded something stays one edit; plain edits while REC is armed are separate")
check("if (pad >= 0 && down && (roll_ready() || (roll_pads && roll_shown()))) { roll_press(pad); continue; }" in _ev,
      "review fix: while a roll is held the pads stay the roller (no hidden step edits after KNOB MODE is let go)")
check("&& (!is_x(i) || !track_unused(i) || G.x_note[x_of(i)])) t = i;" in code(body("drum_track_for")),
      "review fix: an empty T17-T24 never catches a recorded hit by its default note")
_t4 = code(body("tim4_body", HW))
check(r'__asm volatile("mov r0, sp\n\tmov r1, lr\n\tb tim4_body\n\t");' in HW
      and "t4_exc = exc; t4_sp0 = sp_read();" in _t4 and "t4_in = sp_in;" in _t4 and "tim4_slip(1, sp_in, t4_sp0, t4_sp0);" in _t4
      and _t4.find("SLIP_CHECK(2);") < _t4.find("SLIP_CHECK(3);") < _t4.find("SLIP_CHECK(4);")
      and "uint32_t seen = *(const volatile uint32_t *)(t4_in - 4), want = t4_exc;" in _t4
      and "if (seen != want) t4_recheck(seen, want, exc, sp_read());" in _t4,
      "v0.29d diagnostic: TIM4 checks the interrupted frame, its own SP three times and its saved return before returning")
_rc = code(body("t4_recheck", HW))
check("__DSB();" in _rc and "uint32_t slot = *(const volatile uint32_t *)(t4_in - 4), now = t4_exc;" in _rc
      and "int v = crash_t4_verdict(seen, want, slot, now, exc);" in _rc
      and "if (v == T4V_CHANGED) tim4_slip(5, t4_in, t4_sp0, body_sp);" in _rc
      and _rc.find("t4_note.count++;") < _rc.find("if (v == T4V_CHANGED)") < _rc.find("t4_exc = exc;")
      and re.search(r"^t4_note_t t4_note __attribute__\(\(section\(\"\.noinit\"\)\)\);", HW, re.M) is not None,
      "v0.31g: a return-slot mismatch is re-read and judged against the EXC_RETURN TIM4 was handed; noted (in .noinit) "
      "BEFORE a slot that really changed resets the Fire; a stale yardstick is repaired")
_hcr = code(body("host_cmd"))
check("bool tn = t4_note.magic == T4_NOTE_MAGIC;" in _hcr and "crash_boot.t4_exc = tn ? t4_note.exc : 0;" in _hcr
      and _hcr.find("crash_boot.t4_exc = tn") < _hcr.find("crash_reply(&crash_boot, msg + 1);")
      and "crash_snap.magic = 0; t4_note.magic = 0;" in _hcr,
      "v0.31g: 06 reports the LIVE TIM4 check note (v3 reply); 06 01 clears it with the record")
check("crash_record(CRASH_SLIP, f[6], f[5], f[7], kind, sp0, sp_in, ms_ticks, RTC->BKP2R, &dfu);" in code(body("tim4_slip"))
      and "snap_take((const uint32_t *)(sp_now < sp0 ? sp_now : sp0));" in code(body("tim4_slip")),
      "v0.29d diagnostic: a TIM4 slip is recorded (cause 8) with a stack snapshot, then the Fire restarts")
_hc = code(body("host_cmd"))
_hq = _hc[_hc.find("case HC_QUEUE:"):_hc.find("case HC_BARS:")]
check("int r = ctl_queue_pat(h.arg, song, song_len(), PATTERNS, playing || ext_playing, CURPAT, &q);" in _hq
      and "bool song = song_active();" in _hq and "if (r == CQ_QUEUE) queued_pat = q;" in _hq,
      "v0.30 0D: the host's queue follows the PATTERN buttons' rule (song mode = slot; running = either clock)")
check(re.search(r"else if \(r == CQ_NOW\) \{\s*if \(song\) song_goto\(h\.arg\);\s*else \{ CURPAT = \(uint8_t\)h\.arg; queued_pat = -1; \}", _hq) is not None,
      "v0.30 0D while stopped: at once, a song slot via song_goto (like pattern_step)")
check("(uint8_t)(r != CQ_REFUSE), (uint8_t)(CURPAT & 0x7F)," in _hq and "{[5] = 0x0D," in _hq and "host_answer(R, sizeof R);" in _hq,
      "v0.30 0D answers: accepted, the current pattern, the queue")
_bs = code(SRC)
check(re.search(r"^static bool bar_msgs;", SRC, re.M) is not None and _bs.count("bar_msgs =") == 1
      and "bar_msgs = h.arg == 1;" in _hc,
      "v0.30 bar messages are OFF at power-on; only the host's 0E turns them on (nothing self-starts)")
_ps = code(body("play_step"))
check(0 < _ps.find("queued_pat = -1; touched_global(); }") < _ps.find("batch_flush();") < _ps.find("if (bar_msgs && tud_midi_mounted()) {")
      and "ctl_bar_msg(bm, g, PAGE, CURPAT, song_active() ? song_slot : CTL_NO_SLOT)" in _ps,
      "v0.30 0F: sent from play_step after the bar's pattern switch and after the notes, with the pattern now playing")
check("#define HOST_VERSION 14" in SRC, "v0.52a hello says version 14 (14: the commands on port 3 too; 13: 17 patterns; 12: 16 settings; 11: the DAW page 1A-1E gone; 10: host mode on port 3, 22 / 23 gone; 9: the short LED slot + 25; 8: 21-24 ORC mode; 7: 20 remote input, no 03-05; 6: 14-bit DAW levels; 5: the DAW page 1A-1E; 4 = the rolled-back v0.32, skipped; 3: UNIVERSAL 10-15; 2 = v0.30)")
# ── v0.31 UNIVERSAL mode (uni.c holds the rules; these prove main.c uses them) ──
_C = code(SRC)
_ev2 = code(body("handle_events"))
_sm = code(body("set_mode"))
check(re.search(r"if \(!down && idx == IN_PERFORM && ms_ticks - perform_down_ms < 300\)\s*set_mode\(uni_note_next\(mode, perf_last, MODE_MUTE, MODE_FADER\)\);", _ev2) is not None
      and "if (m == MODE_MUTE || m == MODE_FADER) perf_last = m;" in _sm and "if (m == MODE_DRUM || m == MODE_UNI) drum_last = m;" in _sm
      and "if (m == MODE_NOTE || m == MODE_CHORD) note_last = m;" in _sm
      and 0 <= _sm.find("if (mode == MODE_STEP && !song_edit) trkvol_last = trkvol;") < _sm.find("mode = m;")
      and "} else trkvol = trkvol_last;" in _sm,
      "v0.49b each mode button reopens the view it was left on (v0.51 PERFORM: PERFORM mode / FADERS; DRUM: groups / UNIVERSAL; NOTE: NOTE / CHORD; STEP: steps / track faders)")
_nt = _ev2[_ev2.find("case IN_NOTE:"):_ev2.find("case IN_DRUM:")]
_sel = _ev2[_ev2.index("case IN_SELECT:"):_ev2.index("case IN_ALT:", _ev2.index("case IN_SELECT:"))]
check("audition_on" not in _nt and "else if (mode == MODE_STEP && !song_edit && !trkvol && !picker_on()) {" in _sel
      and 0 <= _sel.find("jump_tracks();") < _sel.find("audition_on = !audition_on;") < _sel.find("break;")
      and "if (!was_lit) audition(" in _ev2 and "audition(t, n," in _ev2
      and "audition(t, sv.note," in code(body("step_knob")),
      "STEP: SELECT push toggles audition without switching mode, preview new steps and pitch edits")
check("if (!audition_on || is_cc(t)) return;" in code(body("audition"))
      and "i < PREVIEW" in code(body("add_off")) and "i < NOFFS" in code(body("seq_note_on"))
      and "offs[PREVIEW].live = true;" in code(body("audition")),
      "audition owns a separate off slot, cancelled by a matching sequencer hit")
check("set_mode(picker_on() ? MODE_NOTE : uni_note_next(mode, note_last, MODE_NOTE, MODE_CHORD));" in _nt and _ev2.count("uni_note_next") == 3
      and "note_down_ms" not in code(SRC) and "KEYSET_MS" not in code(SRC)
      and "uni_perform_next" not in _ev2,
      "v0.44 NOTE acts on the press again: the keyboard / CHORD (and back); no hold (the key page is gone)")
check("keyset" not in code(SRC) and "paint_keyset" not in code(SRC) and "nl_scale(" not in code(SRC) and "nl_ov(" not in code(SRC),
      "v0.44 the key page (hold NOTE) and NOTE's layout choices are gone (the owner: CHORD mode's piano controls the key)")
check("led_set(LED_NOTE_Y, mode == MODE_NOTE ? 7 : mode == MODE_CHORD ? (((ms_ticks / 300) & 1) ? 7 : 2) : mode == MODE_STEP && audition_on ? 4 : 1);" in _C
      and "led_set(LED_DRUM_Y, mode == MODE_DRUM ? 7 : mode == MODE_UNI ? (((ms_ticks / 300) & 1) ? 7 : 2) : 1);" in _C
      and "led_set(LED_PERFORM_Y, mode == MODE_MUTE ? 7 : mode == MODE_FADER ? (((ms_ticks / 300) & 1) ? 7 : 2) : 1);" in _C,
      "v0.40 every mode button's second view blinks its light: NOTE in CHORD, v0.51 DRUM in UNIVERSAL, PERFORM in FADERS")
check("#define UNI_LAYER_BTN IN_SHIFT" in SRC and "#define UNI_EDIT_BTN IN_ALT" in SRC
      and _ev2.count("fire_held(UNI_LAYER_BTN)") >= 2 and "fire_held(UNI_EDIT_BTN)" in _ev2,
      "v0.31 the layer button (SHIFT) and the edit button (ALT) are one constant each")
_up = _ev2[_ev2.find("if (pad >= 0 && mode == MODE_UNI) {"):_ev2.find("if (pad >= 0 && mode == MODE_FADER) {")]
check(0 < _ev2.find("if (pad >= 0 && mode == MODE_UNI) {") < _ev2.find("if (pad >= 0 && mode == MODE_FADER) {") < _ev2.find("if (pad >= 0 && mode != MODE_STEP) {")
      and "int n, rel = uni_press(p, &tg, m, &n);" in _up and "midi_sendn(m, n);" in _up
      and "live[pad].cc = rel == UREL_CC; live[pad].off = p.off; live[pad].on = true;" in _up and "} else uni_held |= bit;" in _up,
      "v0.31 a UNIVERSAL pad plays by uni_press; a note / CC hold ends through live[] (its off value), the rest light while held")
check(re.search(r"uni_copy_src = pad;[^\n]*\n\s*\}\s*int ly = fire_held\(UNI_LAYER_BTN\)", _up) is not None
      and "if (src >= 0 && src != pad && fire_held(pad_of_input(src))) {" in _up and "uni_set(pg, uni_pad_key(pad, uni_ed_layer), e, !se)" in _up,
      "v0.31 ALT + tap picks the pad to edit AND plays it; ALT + a pad still held + another pad = copy (off copies as a clear)")
check("if (!down && idx == UNI_EDIT_BTN && mode == MODE_UNI) uni_edit_end();" in _ev2
      and "if (uni_ps[i].state == US_EDIT) { uni_ps[i].state = US_PEND; any = true; }" in code(body("uni_edit_end"))
      and "if (any) save_soon();" in code(body("uni_edit_end")),
      "v0.31 letting ALT go ends the edit: its changes are saved like any edit (3 s later, AUTOSAVE rules)")
_ku = _ev2[_ev2.find("if (uni_ed == 1) {"):_ev2.find("if (mode == MODE_DRUM && !mpcrem && fire_held(IN_ALT) && k < 2)")]
check("uni_edit_pad(&p, uni_ed_kpage, k, v);" in _ku
      and re.search(r"if \(p\.type != UT_OFF\) uni_set\(pg, key, ne, false\);\s*else if \(e\) uni_set\(pg, key, ne, true\);", _ku) is not None,
      "v0.31 editing a pad: the knobs change it live; type off clears it")
check("if (uni_ed != 2) { uni_ed = 2; uni_ed_idx = (G.uni_bank & 3) * 4 + k; dirty = true; continue; }" in _ku
      and "uni_edit_knob(&kn, k, v);" in _ku
      and re.search(r"if \(kn\.type != UK_NONE\) uni_set\(pg, key, ne, false\);\s*else if \(e\) uni_set\(pg, key, ne, true\);", _ku) is not None and "midi_sendn(m, uni_knob_turn(kn, &uni_kv[pg][slot], v, m));" in _ku,
      "v0.31 ALT + turn: the first turn picks the knob (changes nothing), then the knobs edit it; plain turns play the bank's knob")
check("if (row >= 0 && mode == MODE_UNI) { uni_button(row, down); continue; }" in _ev2
      and "if (row >= 0 && !down && ubr[row].on) uni_btn_off(row);" in _ev2
      and _ev2.find("if (row >= 0 && !down && ubr[row].on) uni_btn_off(row);") < _ev2.find("if (row >= 0 && mode == MODE_UNI) { uni_button(row, down); continue; }") < _ev2.find("int m = ctl_row_press("),
      "v0.49 (issue 5; was: do nothing) the mute buttons in UNIVERSAL play their assignment; a held one's release ends it in any mode")
_ub = code(body("uni_button"))
check("if (fire_held(UNI_EDIT_BTN)) { uni_ed = 1; uni_ed_idx = vp; uni_ed_layer = ly; uni_ed_kpage = 0; uni_copy_src = -1; }" in _ub
      and "if (!uni_pad_get(pg, vp, &ly, &p)) return;" in _ub and "int nl = uni_latch_press(uni_lat, uni_pad_key(vp, ly), p, m);" in _ub
      and "ubtn_tog[pg][ly] = (uint8_t)((ubtn_tog[pg][ly] & ~(1u << r)) | (unsigned)tg << r);" in _ub
      and "if (rel != UREL_NONE) { ubr[r].on = 1; ubr[r].cc = rel == UREL_CC;" in _ub
      and "midi_send3((uint8_t)((ubr[r].cc ? 0xB0 : 0x80) | ubr[r].ch), ubr[r].num, ubr[r].cc ? ubr[r].off : 0);" in code(body("uni_btn_off"))
      and "uni_tog[page][0] = uni_tog[page][1] = 0; ubtn_tog[page][0] = ubtn_tog[page][1] = 0;" in code(SRC)
      and "led_set(LED_ROW_G[r], k);" in code(body("paint_uni")),
      "v0.49 a mute button: ALT + press edits it (and plays), latch / toggle / hold like a pad, lit when set up, bright when on")
check("if (np >= 0 && np < UNI_PAGES) { if (uni_ed || uni_copy_src >= 0) uni_edit_end(); uni_latch_off(-1); G.uni_page = (uint8_t)np; touched_global(); pop_kind = 3; pop_ms = ms_ticks; }" in _ev2
      and "else if (mode == MODE_UNI && uni_ed == 1) uni_ed_kpage ^= 1;" in _ev2
      and "else if (mode == MODE_UNI) { G.uni_bank = (uint8_t)((G.uni_bank + 1) & 3); touched_global();" in _ev2,
      "v0.31 GRID = page (an edit ends first; v0.49: the page pops up big), KNOB MODE = bank (editing a pad: its knob page); moving around never starts a save")
check("if (m != MODE_UNI) { if (uni_ed || uni_copy_src >= 0 || uni_unsaved()) uni_edit_end(); uni_held = 0; uni_latch_off(-1); }" in code(body("set_mode")),
      "v0.31 leaving UNIVERSAL ends an edit, forgets held pads, and ends latched notes (review: they hung)")
_sp = code(body("saver_poll"))
check(_sp.find("if (uw.state) return;") == _sp.find("{") + 1 + _sp[_sp.find("{") + 1:].find("if (uw.state) return;")
      and _sp.find("if (uw.state) return;") < _sp.find("if (store2_busy()) {"),
      "v0.31 a host page write owns the flash writer: the saver waits")
check("IS_KIND_UNI(kind) ? store2_begin_src(kind, ulen, uni_save_reader, &UNI_ID[p])" in _sp
      and re.search(r"uni_slots_state\(p, US_PEND, US_SAVE\);\s*uni_cur_init\(&uni_wcur, b, bl, uni_ps, UNI_SLOTS, p, 1u << US_SAVE\);", _sp) is not None
      and "if (others + ulen <= UNI_BUDGET) { kind = KIND_UNI(p); break; }" in _sp,
      "v0.31 page edits are saved as the stored page + its edits, only if every page as stored still fits the budget")
check("static void uni_save_reader(const void *ctx, uint32_t off, uint8_t *dst, uint32_t n) { (void)ctx; uni_cur_read(&uni_wcur, off, dst, n); }" in _C
      and "uni_patched_read(" not in _C[_C.find("static void uni_save_reader("):_C.find("static void saver_poll(")],
      "review 1: the saver reads the page through ONE cursor set up at the start of the save (O(1) per word), never a walk per word")
_us = code(body("uni_size")) + code(body("uni_used_others")) + code(body("uni_set"))
check("uni_cached(page);" in code(body("uni_size")) and "uni_patched_len" not in _us and "uni_patched_sum" not in _us
      and "if (uni_cache[page].ok && uni_cache[page].ver == uni_pver[page]) return;" in code(body("uni_cached"))
      and "uni_cached(p);" in code(body("host_cmd")) and "uni_patched_sum" not in code(body("host_cmd")),
      "review 1: page sizes / sums are cached per page change: a knob detent or a host 14 never walks the pages")
check(re.search(r"if \(!del\) memcpy\(uni_ps\[s\]\.e, e, UNI_ENT\);\s*uni_touch\(page\);", code(body("uni_set"))) is not None
      and "uni_touch(page);" in code(body("uni_slots_state")) and "uni_touch(p);" in code(body("uni_poll"))
      and "for (int p = 0; p < UNI_PAGES; p++) uni_touch(p);" in code(body("compact_all")) and "uni_pver[page]++;" in _C,
      "review 1: every change to a page (an edit, a save, a host write, a clean-up) renews its cached numbers")
_ue = code(body("uni_entry"))
check("uni_index(r, len, uni_ix);" in _ue and "return uni_ix[key] == 255 ? 0 : r + UNI_HDR + UNI_ENT * (uint32_t)uni_ix[key];" in _ue
      and "uni_find(" not in _ue and "uni_find(" not in code(body("paint_uni")) and "uni_find(" not in code(body("uni_pad_get")),
      "review 2: every key (SHIFT too) is looked up by the index: the paint never scans a page per pad")
check(re.search(r"if \(p\.type == UT_LATCH\) \{[^}]*int nl = uni_latch_press\(uni_lat, uni_pad_key\(pad, ly\), p, m\);", _up) is not None
      and "if (page == G.uni_page && (key < 2 * UNI_PADS || key >= 2 * UNI_BTN_VPAD)) uni_latch_off(key >> 1);" in code(body("uni_set"))
      and code(body("uni_set")).find("uni_latch_off(key >> 1);") < code(body("uni_set")).find("uni_ps[s].page = (int8_t)page;")
      and "if (G.uni_page == p) uni_latch_off(-1);" in code(body("uni_poll")) and "uni_latch_off(-1);" in code(body("uni_drop_edits"))
      and "p.type == UT_LATCH && uni_latch_on(uni_lat, uni_pad_key(pad, ly))" in code(body("paint_uni"))
      and "int n = uni_latch_release(uni_lat, pad, m, sizeof m);" in code(body("uni_latch_off")) and "uni_latch_init(uni_lat);" in code(body("main")),
      "review 3: a latched note goes off with what it SENT: on its next press, before its pad changes, on a host write of its page, a page change, leaving")
_hb = _C[_C.find("static void uni_host_begin("):_C.find("static void uni_host_chunk(")]
_hl = _C[_C.find("static void uni_host_clear("):_C.find("static void uni_poll(")]
check(re.search(r"\{\s*if \(uni_host_busy\(\)\) \{ uni_ack\(0x10, UR_BUSY, page\); return; \}", _hb) is not None
      and 0 < _hb.find("uni_host_busy()") < _hb.find("store2_cancel();") < _hb.find("uw.done = 0;")
      and re.search(r"\{\s*if \(uni_host_busy\(\)\) \{ uni_ack\(0x15, UR_BUSY, page\); return; \}", _hl) is not None
      and 0 < _hl.find("uni_host_busy()") < _hl.find("uw.done = 0;")
      and "return uw.state == 2 || (uw.state == 0 && store2_busy());" in code(body("uni_host_busy")),
      "review 4: a busy begin / clear is answered BUSY before anything of the write under way is touched")
check("if (uw.state && uw.page == page && uw.len > s) s = uw.len;" in code(body("uni_size"))
      and "uni_drop_edits(udrop, \"edits dropped\");" in _sp and "if (udrop < 0) udrop = p;" in _sp
      and "uni_drop_edits(p, \"edits replaced\");" in code(body("uni_poll")),
      "review 5: a host write's size is reserved while it runs; edits that can never fit are dropped (said on screen), never stuck")
check("else if (!store2_busy() && IS_KIND_UNI(saving_kind)) { uni_slots_state(saving_kind - KIND_UNI(0), US_SAVE, US_FREE);" in _sp
      and "else if (IS_KIND_UNI(saving_kind)) uni_slots_state(saving_kind - KIND_UNI(0), US_SAVE, US_PEND);" in _sp
      and "else if (!store2_busy() && IS_KIND_PAT(saving_kind)) steps_saved[" in _sp and "else if (IS_KIND_PAT(saving_kind)) pat_dirty |=" in _sp,
      "v0.31 a saved page frees its edits, a failed one keeps them; the pattern branches never see a page kind (kinds 49-56)")
_ca = code(body("compact_all"))
check("int r = compact_run(&c, &kept);" in _ca and "&undo_buf[0][0], sizeof undo_buf, sizeof batch, batch, &paint_saved[0][0], paint_has," in _ca
      and 0 < _ca.find("if (r == CP_REFUSED) return false;") < _ca.find("if (kept) { undo_pat = -1; undo_len[0] = undo_len[1] = 0; undo_open = false; }")
      and "batch_flush();" in _ca and "store2_erase" not in _ca,
      "v0.31 the clean-up is compact.c's (tested on his real area): pages in the undo + batch buffers; refused = nothing touched, undo kept")
check("if (s >= 0 && uni_ps[s].state == US_SAVE) uni_save_cancel(page);" in code(body("uni_set"))
      and "if (!del && uni_size(page) + uni_used_others(page) > UNI_BUDGET) {" in code(body("uni_set"))
      and "store2_cancel(); saving_kind = -1; save_run = false;" in code(body("uni_save_cancel")),
      "v0.31 an edit to a page being saved cancels that save (it never counts); an edit that would overflow the budget is refused")
_hc2 = _C[_C.find("static void uni_host_commit("):_C.find("static void uni_host_clear(")]
check("r = !pl ? UR_FAIL : uni_sum(pl, uw.len) != sum ? UR_SUM : uni_check(pl, uw.len);" in _hc2
      and "if (r != UR_OK) { store2_cancel(); uw.state = 0; }" in _hc2 and "uw.state = 2;" in _hc2,
      "v0.31 a host page is checked IN FLASH (sum + every field) before its commit word; a bad one never counts")
_po = code(body("uni_poll"))
check("8u + (have == uw.len ? (have + 3u) / 4u : have / 4u)" in _po and "if (wd < target) store2_step(target - wd > 8 ? 8 : target - wd);" in _po
      and _po.find("if (!quiet) return;") < _po.find("store2_step(")
      and "if (uw.state == 1 && ms_ticks - uw.last_ms > 3000) { store2_cancel(); uw.state = 0; uni_touch(uw.page); return; }" in _po,
      "v0.31 a host write is programmed in quiet moments only, never past what has arrived, and dropped after 3 s of silence")
check("uni_drop_edits(p, \"edits replaced\");" in _po and "uni_values_reset(p);" in _po
      and "if (uni_ps[i].state != US_FREE && uni_ps[i].page == page) { uni_ps[i].state = US_FREE; any = true; }" in code(body("uni_drop_edits"))
      and "for (int p = 0; p < UNI_PAGES; p++) uni_values_reset(p);" in code(body("main")),
      "v0.31 knob values / toggles are not saved: at power-on and after the host rewrites a page they start fresh")
check("uint8_t uni_page, uni_bank;" in SRC and "sizeof(global_t) == 920" in SRC and "G.uni_page %= UNI_PAGES; G.uni_bank &= 3;" in code(body("main")),
      "v0.31 page + bank ride along in the settings record (appended; an older save = page 1, bank 1)")
check("uni_unsaved() ||" in code(body("unsaved")) and "|| uni_dirty()) && !save_due && !save_run) save_soon();" in code(body("commit_pending"))
      and "|| uni_dirty();" in code(body("menu_save_now")),
      "v0.31 page edits show the star, are saved at STOP and by SAVE NOW")
_ml = code(body("main"))
check("if (loop_last_us) { uint32_t dl = now - loop_last_us; if (dl > loop_max_us) loop_max_us = dl; }" in _ml
      and _ml.find("uint32_t now = us_now();") < _ml.find("loop_last_us = now;") < _ml.find("tud_task();")
      and "(uint8_t)(lmax >> 7 & 0x7F), (uint8_t)(lmax & 0x7F)," in code(body("host_cmd")) and "if (h.arg == 1) { loop_max_us = 0;" in code(body("host_cmd")),
      "v0.31 07 reports the longest main-loop pass (us), 07 01 starts it over: stalls are MEASURED on the chip")
_mt = code(body("midi_task"))
check("if ((pkt[0] & 0xF) == 0xB) fader_follow(pkt[1], pkt[2], pkt[3]);" in _mt
      and "for (uint8_t i = 0; i < n; i++) midi_in_byte(pkt[1 + i], now);" in _mt,
      "v0.31c a CC packet from the host goes to fader_follow; every byte still goes to midi_in_byte as before (clock / SysEx untouched)")
# ── v0.36: the DAW port (USB cable 1) ──
check("if (pkt[0] >> 4) { daw_in_packet(pkt); continue; }" in _mt
      and _mt.find("if (pkt[0] >> 4) { daw_in_packet(pkt); continue; }") < _mt.find("fader_follow(") < _mt.rfind("midi_in_byte("),
      "v0.36 a packet on cable 1 (the DAW port) goes to the DAW side BEFORE fader_follow / midi_in_byte: a DAW's clock, CCs and SysEx never reach the sequencer")
_ds = code(body("daw_send"))
check("tud_midi_packet_write(pkt);" in _ds and "stream_write" not in _ds and "DAW_CABLE << 4" in _ds
      and "(end ? 4 + k : 4)" in _ds,
      "v0.36 daw_send packs its own cable-1 packets (never stream_write: TinyUSB has one stream state per interface); SysEx CIN 4 / 5-7")
USBD = code(open(os.path.join(HERE, "usb_descriptors.c"), encoding="utf-8").read().replace("\r\n", "\n"))
check("#define MIDI_CABLES 3" in USBD and "TUD_MIDI_DESC_JACK_DESC(1, STR_JACK_SEQ)," in USBD and "TUD_MIDI_DESC_JACK_DESC(2, STR_JACK_DAW)," in USBD
      and "TUD_MIDI_DESC_JACK_DESC(3, 7)," in USBD and '"FL STUDIO FIRE",' in USBD
      and "TUD_MIDI_JACKID_IN_EMB(1), TUD_MIDI_JACKID_IN_EMB(2), TUD_MIDI_JACKID_IN_EMB(3)," in USBD
      and "TUD_MIDI_JACKID_OUT_EMB(1), TUD_MIDI_JACKID_OUT_EMB(2), TUD_MIDI_JACKID_OUT_EMB(3)," in USBD
      and ".bcdDevice          = 0x0002," in USBD,
      "v0.36 + v0.49b the USB descriptor has three MIDI cables (seq, DAW, host = jack 'FL STUDIO FIRE'), both endpoints list all three; bcdDevice 2")
_mt3 = code(body("midi_task"))
_mt3 = _mt3[_mt3.find("if (pkt[0] >> 4 == 2) {"):_mt3.find("if (pkt[0] >> 4) { daw_in_packet(pkt); continue; }")]
check(_mt3.startswith("if (pkt[0] >> 4 == 2) {") and "daw_in_packet" not in _mt3
      and "if (!hostm) continue;" in _mt3 and "if (cin == 0xB) hm_cc(pkt[2], pkt[3]);" in _mt3
      and "else if (cin >= 0x4 && cin <= 0x7) for (uint8_t i = 0; i < n; i++) if (hm_byte(pkt[1 + i]) & HM_OLED_DONE) hostm_flush = true;" in _mt3,
      "v0.49b port 3 (cable 2) = host mode: its CCs are button lights, its SysEx Akai's colours / screen; ignored while host mode is off; never the DAW side or the sequencer")
_h3 = code(body("host3_send"))
check("tud_midi_packet_write(pkt);" in _h3 and "2u << 4 | a >> 4" in _h3 and "stream_write" not in _h3,
      "v0.49b host mode sends one cable-2 packet per message (never the cable-0 stream)")
_ff = code(body("fader_follow"))
check("ctl_fader_follow(G.fad_val, G.fad_ch, G.fad_cc, G.fad_n, st, num, val)" in _ff
      and "if (m && mode == MODE_FADER && (m >> fad_top & ((1u << VIEW_ROWS) - 1u))) dirty = true;" in _ff,
      "v0.31c a host CC sets the faders by ctl_fader_follow (tested) and repaints only when a changed fader is on screen")
check(_ff != "" and not re.search(r"midi_send|fader_send|batch_add|touched_|edited_|save_|global_dirty", _ff),
      "v0.31c following the host sends nothing back and starts / marks no save")
# ── v0.31d: the DAW page = a second fader set the host defines, run by the SAME fader code ──
_fs = code(body("fset"))
check("fset_t s = {G.fad_val, G.fad_n, &fad_top, false};" in _fs
      and "if (mode == MODE_DAW) { s.val = daw.val; s.n = daw.n; s.top = &daw_top; s.daw = true; }" in _fs,
      "v0.31d fset(): the saved FADERS set unless the DAW page is on screen")
_pf = code(body("paint_faders"))
check("fset_t s = fset();" in _pf and "const uint8_t *rgb = s.daw ? daw.rgb[f] : FAD_RGB[G.fad_col[f] & 15];" in _pf
      and "bool add = !s.daw && f == s.n;" in _pf and "else if (add && c == 0) R = Gn = B = 1;" in _pf,
      "v0.31d the pads paint the set on screen: the DAW page in the host's colours, no + row there")
check("else if (fader_mode()) paint_faders();" in code(body("paint")),
      "v0.31d the DAW page paints through paint_faders (the same bright / tip / dark rule)")
_fset = code(body("fader_set"))
_dsf = code(body("daw_set_fine"))
check("if (s.daw) { daw_set_fine(f, ctl_daw_tap_fine(v)); return; }" in _fset and "if (!ctl_fset_set(s.val, f, v)) return;" in _fset
      and "fader_send(f); touched_global();" in _fset
      and "if (!ctl_daw_level(&daw, f, fine)) return;" in _dsf and "daw_fader(f, daw.fine[f], ms_ticks);" in _dsf and "midi_send" not in _dsf
      and not re.search(r"touched_|edited_|save_|global_dirty|fader_send", _dsf),
      "v0.31f a level moved on the Fire: FADERS sends its CC + arms the lazy save; DAW mode's rows go to the DAW and save nothing")
_dk = code(body("daw_knob"))
check("int step = ctl_daw_knob_step(now - last[k & 3]);" in _dk and "daw_set_fine(row, daw.fine[row] + v * step);" in _dk,
      "v0.31f a DAW knob moves the 14-bit level by the accelerated step")
_sf = code(body("scroll_faders"))
check("int edge = ctl_fset_scroll(s.top, d, fad_max_top());" in _sf
      and "return ctl_fset_max_top(s.n, !s.daw, MAXFADERS, VIEW_ROWS);" in code(body("fad_max_top")),
      "SELECT scrolls the fader rows on screen; DAW mode has no + row")
check("if (pad >= 0 && mode == MODE_FADER) {" in _ev2 and "int f = fad_top + pad / 16;" in _ev2 and "if (f < G.fad_n) fader_set(f, ((pad % 16) * 127 + 7) / 15);" in _ev2,
      "v0.31d a tap on a column sets that row of the set on screen")
_kf = _ev2[_ev2.find("if (mode == MODE_FADER) {\n            if (held_row >= 0) {"):]
_kf = _kf[:_kf.find("if (mode == MODE_UNI)")]
check("if (f >= G.fad_n || k > 1) continue;" in _kf and "else if (fad_top + k < G.fad_n) fader_set(fad_top + k, G.fad_val[fad_top + k] + v);" in _kf
      and "else if (daw_top + k < daw.n) daw_knob(k, daw_top + k, v);" in code(body("dawm_events")),
      "v0.31d knobs 1-4 fine-tune the visible rows (FADERS here, DAW mode's in dawm_events); a held FADERS row = its set-up")
check(re.search(r"\} else if \(mode == MODE_FADER\) \{\s*scroll_faders\(d\);", _ev2) is not None
      and "if (fader_mode()) { scroll_faders(d); return; }" in code(body("scroll_tracks")),
      "v0.31d SELECT turn and SHIFT + PATTERN scroll the DAW page too")
check("MODE_DAW" not in _ev2 and "s.daw" not in _ev2 and "fader_mode()" not in _ev2 and "else if (dawm) dawm_events();" in code(body("main")),
      "v0.51 DAW mode's rows are only ever worked by dawm_events: handle_events (never run in DAW mode) has no case for them")
check("HC_DAWN" not in code(SRC) and "HC_DAWROW" not in code(SRC) and "HC_DAWLVL" not in code(SRC) and "pi_page" not in code(SRC) and "ctl_daw_level_msg" not in code(SRC),
      "v0.51 the Pi's DAW page (1A-1E) is gone: no button opened it any more (the owner: host mode instead), and its flash pays for the count-in")
check("if (mode == MODE_DAW && row >= daw_top && row < daw_top + VIEW_ROWS) dirty = true;" in code(body("daw_dirty")),
      "v0.31d a host change repaints only when the DAW page is on screen and the row is visible")
check("daw" not in code(body("fader_follow")) and "MODE_DAW" not in code(body("fader_follow")),
      "v0.31d faders-follow-CCs (v0.31c) still only touches the saved FADERS set")
check("menu_daw_now" not in code(SRC) and '"Pi DAW page"' not in SRC and '"DAW page"' not in SRC
      and re.findall(r"set_mode\(MODE_DAW\)", code(SRC)) == ["set_mode(MODE_DAW)"] and "set_mode(MODE_DAW);" in code(body("dawm_enter")),
      "v0.51 the Pi's DAW page cannot be opened any more (the owner: host mode instead): only DAW mode shows MODE_DAW")
_gc = code(SRC); _ge = _gc.find("} global_t;"); _gs = _gc.rfind("typedef struct", 0, _ge)
check(re.search(r"^static ctl_daw_t daw;", SRC, re.M) is not None and "sizeof(global_t) == 920" in SRC and 0 <= _gs < _ge and "daw" not in _gc[_gs:_ge].replace("daw_proto", ""),
      "v0.31d the DAW page lives in RAM only: not in the saved settings (global_t unchanged)")
# ---- v0.31r remote input (remote.c rules, remote_test): the host's presses / turns take the SAME path as real ones ----
_fe = code(body("fire_event", HW))
check("if (evq_r == evq_w) return rin_event(&rin);" in _fe, "v0.31r fire_event: the host's events come after the real queue is empty")
check("|| rin_held(&rin, idx)" in code(body("fire_held", HW)), "v0.31r fire_held: held by the host counts as held (SHIFT / ALT combos)")
check("return v + rin_turn_take(&rin, RIN_SELECT);" in code(body("fire_encoder_take", HW)), "v0.31r SELECT: the host's detents are added")
check("return v + rin_turn_take(&rin, k);" in code(body("fire_knob_take", HW)), "v0.31r knobs: the host's detents are added")
check("rin" not in code(body("tim4_body", HW)) and "rin" not in code(body("encoder_step", HW)) and "rin" not in code(body("ev_push", HW)),
      "v0.31r TIM4 (the crash suspect) is untouched: nothing of the remote input runs in the interrupt")
_he = code(body("handle_events"))
check(0 <= _he.find("rin_tick(&rin, ms_ticks);") < _he.find("fire_event()"),
      "v0.31r the quiet timeout runs before the events, so its releases are handled in the same pass")
_hc = code(body("host_cmd"))
_hi = _hc[_hc.find("case HC_INPUT:"):]
check("case HC_INPUT:" in _hc and "rin_cmd(&rin, h.arg, h.data, h.len, ms_ticks)" in _hi[:400]
      and "0x20, (uint8_t)(h.arg & 0x7F), (uint8_t)res, rin.armed}; host_answer(msg, sizeof msg);" in re.sub(r"\s+", " ", _hi[:500]),
      "v0.31r host 20 goes to rin_cmd and is answered 20 <sub> <result> <armed>")
# ---- v0.40: several step pads held at once (ctl_hold_*, ctl_test) + per-step velocity on SELECT ----
_sv = code(SRC)
check("int rt, rs, tap = ctl_hold_release(&hold, pad, &rt, &rs);" in _sv and "if (tap == 1) { steps_set(CURPAT, rt, rs, 0, 0); edited_pattern(CURPAT); }" in _sv
      and "if (tap >= 0) { hold_sync(); dirty = true; }" in _sv,
      "v0.40 letting go of ANY held step pad: an untouched lit one is a tap (off), an edited one stays (11-11 fix: several off at once)")
check("int hi = ctl_hold_add(&hold, pad, t, s, was_lit);" in _sv and "if (hi >= 0) {" in _sv and "ctl_step_displace(" not in _sv,
      "v0.40 a step pad pressed joins the pads already held (no longer turns the previous one off on the spot)")
check(re.search(r"for \(int i = 0; i < hold\.n; i\+\+\) \{\s*int r = step_knob\(hold\.e\[i\]\.t, hold\.e\[i\]\.s, k, v, i == hold\.n - 1\);\s*"
                r"if \(r > got\) got = r;\s*\}\s*if \(got\) ctl_hold_turned\(&hold\);", _sv) is not None,
      "v0.40 a knob turned with steps held edits EVERY held step (and marks them all edited)")
check(re.search(r"else if \(mode == MODE_STEP && hold\.n && held_row < 0 && !picker_on\(\)\) \{\s*step_vel_turn\(d \* \(fire_held\(IN_ALT\) \? 10 : 1\)\);", _sv) is not None
      and _sv.find("else if (fire_held(IN_SHIFT)) {             /* SHIFT + SELECT: tempo") < _sv.find("step_vel_turn(d * (fire_held(IN_ALT)"),
      "v0.40 SELECT with steps held = their velocity (ALT: x10); SHIFT + SELECT stays tempo")
_vt2 = code(body("step_vel_turn"))
check("if (i == hold.n - 1 && old != sv.vel)" in _vt2
      and "audition(hold.e[i].t, sv.note, sv.vel);" in _vt2
      and "audition(t, sv.note, LEVEL_VEL[sv.b & 3]);" in _sv
      and "ctl_trk_vel(vel, trk_level(t))" in code(body("audition")),
      "velocity preview uses the newest changed held step or SHIFT level and scales by track volume")
check("for (int i = 0; i < hold.n; i++) {" in _vt2 and "int old = ctl_step_vel(LEVEL_VEL[sv.b & 3], sv.vel);" in _vt2
      and "sv.vel = (uint8_t)ctl_vel_turn(old, d);" in _vt2
      and "ctl_hold_turned(&hold);" in _vt2 and "edited_pattern(CURPAT);" in _vt2,
      "v0.40 the velocity turn moves every held step from where it was (a level-only step starts at its level), then counts as an edit")
check("if (hold.n && held_row < 0 && (fire_knob_pending(0) || fire_knob_pending(1) || fire_knob_pending(2) || fire_knob_pending(3) || fire_encoder_pending()))" in _sv
      and 0 <= code(body("handle_events")).find("fire_encoder_pending()))") < code(body("handle_events")).find("while ((e = fire_event()) >= 0) {"),
      "v0.40 a knob / SELECT turn waiting when a held step pad is let go counts as an edit BEFORE the release (never erases it)")
check("sv.b = (uint8_t)((st & ~3) | (lv == LV_ACCENT ? LV_SOFT : lv == LV_SOFT ? LV_NORMAL : LV_ACCENT)); sv.vel = 0;" in _sv,
      "v0.40 SHIFT + pad cycles the level and drops a SELECT velocity (the levels are presets again)")
check("int k = sv.vel ? ctl_vel_bright(sv.vel) : LEVEL_BRIGHT[lv];" in _sv and "(uint8_t)level_shown(CURPAT, t, st)" in _sv,
      "v0.40 a step's own velocity shows: pad brightness and the screen's step size")
_rs = code(body("record_step"))
check("v.note = note; v.ch2 = v.ch3 = v.ch4 = 0; v.vel = vel;" in _rs and "v.b = (uint8_t)((old & ~3) | lv); v.vel = vel;" in _rs and "ctl_step_vel(LEVEL_VEL[lv], vel) > ctl_step_vel(LEVEL_VEL[old & 3], v.vel)" in _rs
      and "record_hit(note, (uint8_t)(ch + 1), lv, grid_lvl(g) ? vel : 0, now);" in _sv,
      "v0.40 the 16-level pads record their exact velocity; a drum hit never lowers a louder step")
# ---- v0.33: 22 LED levels (ledpat.h, ledpat_test) with TIM4's timing untouched; ORC mode = host mode (hostm.c, hostm_test) ----
HWH = open(os.path.join(HERE, "fire_hw.h"), encoding="utf-8").read().replace("\r\n", "\n")
_t4 = code(body("tim4_body", HW))
check(0 < _t4.find("uint32_t lit = led_lit[frame < LED_FRAMES ? frame : 0];") < _t4.find("for (int b = 0; b < CHAIN; b++) out[b] = (uint8_t)~ledpat_byte(&led_level[b * 8], lit);")
      < _t4.find("frame = (uint8_t)((frame + 1) % LED_FRAMES);") < _t4.find("latch(0);") and "ledpat_bits" not in _t4 and "ledpat_lit" not in _t4 and _t4.count("led_lit[") == 1,
      "v0.33 / v0.34d TIM4 lights an LED from its level's frame pattern (one word of a RAM table per pass, bounded index), 21 frames a cycle; no pattern is computed in the interrupt")
_hi = code(body("fire_hw_init", HW))
check(0 < _hi.find("for (int f = 0; f < LED_FRAMES; f++) led_lit[f] = ledpat_lit(f, LED_FRAMES);") < _hi.find("TIM4->CR1 = TIM_CR1_CEN;")
      and "TIM4->PSC = 83;" in _hi and "TIM4->ARR = 499;" in _hi and "DMA" not in code(HW),
      "v0.33 the pattern table is filled before TIM4 starts, and TIM4 is still one interrupt every 500 us with no DMA (the 2026-10-13 driver's changes are NOT here)")
check("ledpat_fine(level);" in code(body("led_set", HWH)),
      "v0.33 every old 0-7 level is stored as its fine level (led_set)")
_mn = code(body("main"))
check("if (flm || hostm) akai_events(); else if (dawm) dawm_events(); else if (paintm) paintm_events(); else handle_events(now);" in _mn,
      "v0.33 / v0.49b in host mode (and FL Studio mode) the presses go to akai_events, never to the sequencer's controls")
check("if (dirty && !hostm && !flm) paint();" in _mn and "if (hostm || flm) { if (hostm_flush && oled_flush()) hostm_flush = false; }" in _mn
      and 0 < _mn.find("if (hostm || flm) { if (hostm_flush") < _mn.find("render();"),
      "v0.33 in ORC mode the Fire neither paints the pads nor renders its screen: the ORC's bitmap is flushed as it arrived")
_mb = code(body("midi_in_byte"))
check(0 < _mb.find("if (b == 0xFC) { stop(false); return; }") < _mb.find("if (flm && (hm_byte(b) & HM_OLED_DONE)) hostm_flush = true;") < _mb.find("if (b == 0xF0) { sx_on = true; sx_len = 0; sx_cab = in_cab; }"),
      "v0.39f Akai-format colours / bitmaps on port 1 reach hm_byte only in FL Studio mode (v0.49b: host mode's come on port 3), after the clock bytes (the sequencer still follows the clock)")
_he2 = code(body("akai_events"))
check("void (*out)(uint8_t, uint8_t, uint8_t) = flm ? flm_send3 : host3_send;" in _he2
      and 0 < _he2.find("if (!flm) {") < _he2.find('if (hm_exit(e, fire_held(IN_SHIFT))') < _he2.find("if (hm_fl_input(e, m)) out(m[0], m[1], m[2]);")
      and "out(0xB0, HM_FL_SELECT_CC, hm_rel(d));" in _he2 and "out(0xB0, (uint8_t)(HM_FL_KNOB_CC + k), hm_rel(d));" in _he2,
      "v0.49b host mode: SHIFT + BROWSER leaves before anything is sent (not in FL Studio mode); pads / buttons as Akai's notes, SELECT / knobs as CC 76 / 10-13, to FL (port 1) or the host port (3)")
check('if (!flm && hostm_kept && hm_quiet(ms_ticks, hostm_seen)) { hostm_leave("host gone"); return; }' in _he2
      and "hostm_kept = false;" in code(body("hostm_enter")),
      "v0.33 / v0.49b a host that keeps host mode alive (21) and goes quiet cannot strand the Fire; one entered from the menu (FL, Bitwig ...) is not timed out")
_hm = case_text("HC_HOSTM")
check("if (h.arg == 1 && !hostm) { hostm_enter(); hostm_kept = hostm; break; }" in _hm and 'if (h.arg == 0 && hostm) { hostm_leave("host off"); break; }' in _hm
      and "if (hostm) { hostm_seen = ms_ticks; hostm_kept = true; }" in _hm and "hostm_say();" in _hm,
      "v0.33 host 21: on / off / still here, each answered with the state")
_en = code(body("hostm_enter"))
_lv = code(body("hostm_leave"))
check("live_release(pad);" in _en and "if (roll_pads >> pad & 1) roll_release(pad);" in _en and "uni_latch_off(-1);" in _en
      and 0 < _en.find("hostm = true; hostm_seen = ms_ticks;") < _en.find("hostm_wait = 2; ps_down = false;") < _en.rfind("hostm_say();")
      and "leds_clear();" not in _en and "hostm_flush" not in _en
      and "if (!tud_midi_mounted())" in _en and "hm_reset();" in _en,
      "v0.33 entering ORC mode lets go of every held note / roll / latch first, starts the quiet timer and tells the host")
_lk = code(body("hostm_look"))
check(0 <= _lk.find("if (hostm_wait != 2) return;") < _lk.find("leds_clear();") < _lk.find("hm_buttons();")
      and re.search(r"if \(!hostm\) continue;\s*hostm_look\(\);\s*if \(cin == 0xB\) hm_cc", code(body("midi_task"))) is not None
      and "if (hostm_wait && ms_ticks - hostm_seen >= 100) { hostm_look(); hostm_wait = 0; hostm_flush = true; }" in code(body("akai_events")),
      "v0.51b no picture in between: the sequencer's lights and screen stay until the host's first message, or 100 ms")
check("-nostartfiles" in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "Makefile")).read() and "void __attribute__((used)) __libc_init_array(void) {}" in SRC,
      "v0.51b no C++ start-up code: the reset code's __libc_init_array is the empty one")
check("hostm = false;" in _lv and "leds_clear();" in _lv and "dirty = true;" in code(body("go_back")) and "go_back();" in _lv and "hostm_say();" in _lv
      and "led_set" not in code(body("play_step")) and "draw_" not in code(body("play_step")),
      "v0.33 leaving repaints the sequencer and tells the host; play_step touches no light and no screen (so it can run under ORC mode)")
check("for (int i = 0; i < IN_COUNT; i++) if (fire_held(i)) hostm_eat[i >> 3] |= (uint8_t)(1u << (i & 7));" in _en
      and 0 < _he2.find("hostm_eat[ei >> 3] &= (uint8_t)~(1u << (ei & 7));") < _he2.find("if (!(e & 0x80)) continue;") < _he2.find("if (hm_fl_input(e, m))"),
      "v0.33 an input already down when ORC mode begins (SELECT on the menu row) never sends the ORC a release it saw no press for")
check('{"Host mode",   0, MK_ACT,    0, 0, .act = menu_host_now}' in SRC and "hostm_enter();" in code(body("menu_host_now"))
,
      "v0.33 BROWSER > ORC mode is the host-mode toggle; PI VU cannot take the pads while it is on")
# ---- v0.33b stability (the 2026-11-11 crashes = TIM4's entry instruction fetched with one bit wrong) ----
check("FLASH->ACR = FLASH_ACR_LATENCY_3WS | FLASH_ACR_PRFTEN | FLASH_ACR_ICEN | FLASH_ACR_DCEN;" in code(body("clock_init"))
      and "LATENCY_2WS" not in code(SRC),
      "v0.33b the flash is read with 3 wait states (2 has no margin at 84 MHz)")
_t4 = code(body("tim4_body", HW))
check(0 < _t4.find("bool entry_ok = crash_t4_entry_ok(sp_in, t4_sp0);") < _t4.find("if (entry_ok) {") < _t4.find("const volatile uint32_t *f = (const volatile uint32_t *)sp_in;")
      < _t4.find("} else {") < _t4.find("t4_in = t4_sp0;") < _t4.find("t4_entry_note(sp_in, exc);") < _t4.find("canary_watch_arm("),
      "v0.33b TIM4 looks at the entry address before it reads through it: an impossible one is noted, never dereferenced, never a reset")
check(re.search(r"if \(entry_ok\) \{\s*uint32_t seen = \*\(const volatile uint32_t \*\)\(t4_in - 4\), want = t4_exc;\s*"
                r"if \(seen != want\) t4_recheck\(seen, want, exc, sp_read\(\)\);\s*\}\s*\}\s*$", _t4) is not None,
      "v0.33b the return-slot check (found from the entry address) is skipped for a pass whose entry address was impossible")
_en2 = code(body("t4_entry_note", HW))
check("t4_note.count++;" in _en2 and "t4_note.kind = T4V_ENTRY;" in _en2 and "t4_note.seen = sp_in; t4_note.want = t4_sp0;" in _en2
      and "tim4_slip" not in _en2 and "T4_NOTE_MAGIC" in _en2,
      "v0.33b the entry misread is counted in the TIM4 note (kind 4, what it was handed, its own SP): that count is the misread counter")
_kp = code(body("fire_knobs_poll", HW))
check(0 < _kp.find("knob_init = true;") < _kp.find("ADC1->SQR3 = 17;") < _kp.find("if (r > vdd_stat.hi) vdd_stat.hi = r;")
      and "ADC1->SQR3 = 0;" in code(body("adc_read0", HW)) and "ADC_CCR_TSVREFE" in code(body("fire_hw_init", HW))
      and "ADC1->SMPR1 = 7u << 21;" in code(body("fire_hw_init", HW)) and "vdd" not in _t4,
      "v0.33b the supply is read (reference channel 17) after the knobs, in the main loop, never in TIM4; the knob read sets its own channel")
check("if (h.arg == 1) { loop_max_us = 0; fire_vdd_reset(); }" in code(body("host_cmd")), "v0.33b 07 01 also restarts the supply's low / high marks")
# ---- v0.34: a second, SHORT LED slot per chain pass (about 200 brightness steps); the pass and the scan are unchanged ----
_t4 = code(body("tim4_body", HW))
_l1 = _t4.find("latch(0);")
_x1 = _t4.find("*(volatile uint8_t *)&SPI2->DR = out[i];")
_r1 = _t4.find("in[i] = *(volatile uint8_t *)&SPI2->DR;")
_l2 = _t4.find("latch(0);", _l1 + 1)
_g = _t4.find("t4_gap_us = (uint8_t)(g > 255 ? 255 : g);")
_x2 = _t4.find("*(volatile uint8_t *)&SPI2->DR = out2[i];")
check(0 < _t4.find("uint32_t c0 = TIM4->CNT;") < _l1 < _x1 < _r1 < _l2 < _g < _x2 < _t4.find("SLIP_CHECK(3);")
      and _t4.count("latch(0);") == 2 and _t4.count("latch(1);") == 2,
      "v0.34 one pass = latch, shift the long frame in (the buttons come out), latch, shift the short frame in: two latches, in that order")
_s3 = _t4.find("SLIP_CHECK(3);")
check(_t4.count("in[i] = ") == 1 and _t4.count("uint8_t v = in[i];") == 1
      and "SPI_SR_RXNE" not in _t4[_x2:_s3] and _t4.count("while (!(SPI2->SR & SPI_SR_RXNE)) {}") == 1
      and re.search(r"SPI2->DR = out2\[i\];\s*\}\s*while \(!\(SPI2->SR & SPI_SR_TXE\)\) \{\}\s*while \(SPI2->SR & SPI_SR_BSY\) \{\}\s*"
                    r"\(void\)\*\(volatile uint8_t \*\)&SPI2->DR; \(void\)SPI2->SR;", _t4[_x2:_s3]) is not None,
      "v0.34 / v0.34e the buttons are read ONCE a pass, from the first shift (byte by byte, as before); the second shift goes out back to back, "
      "is waited out (buffer empty, then not busy), and its bytes are thrown away with the overrun flag cleared")
check(_x1 < _t4.find("if (dual) out2[i] = (uint8_t)~ledpat_byte(&led_fine[i * 8], lit);") < _t4.find("while (!(SPI2->SR & SPI_SR_RXNE)) {}", _x1) < _r1
      and _t4.count("out2[i] = ") == 1 and "TIM4->ARR" not in _t4 and "TIM4->PSC" not in _t4 and "DMA" not in code(HW),
      "v0.34 / v0.34d the short frame comes from led_fine through the same pattern word, built (only in ORC mode) while the long frame's byte is on the wire; TIM4 never touches its own period, and there is still no DMA")
check("led_level[idx] = led_fine[idx] = ledpat_fine(level);" in code(body("led_set", HWH))
      and "memset((void *)led_fine, 0, sizeof led_fine);" in code(body("leds_clear", HW)),
      "v0.34 every old 0-7 level lights BOTH slots alike (led_set), so the sequencer's lights keep their exact on-time; clearing clears both")
check("HC_FINEW" not in SRC
      and "hm_init(fb, led_level, led_fine, LED_FRAMES);" in code(body("main"))
      and "if (t4_gap_us) { int w = (int)((t4_gap_us * 256u + 250u) / 500u); if (w != hm_weight()) hm_set_weight(w); }" in code(body("akai_events")),
      "v0.34 host mode keeps the short slot's share on its MEASURED length (host 25, which showed it, is gone since v0.52a)")
# ---- v0.34b: the short slot only while ORC mode needs it (v0.34 measured 208 us of every 500 in TIM4 with both always on) ----
_t4 = code(body("tim4_body", HW))
_d = _t4.find("if (dual) {")
check(0 < _t4.find("uint8_t dual = led_dual;") < _t4.find("in[i] = *(volatile uint8_t *)&SPI2->DR;") < _d < _t4.find("latch(0);", _t4.find("latch(0);") + 1)
      < _t4.find("*(volatile uint8_t *)&SPI2->DR = out2[i];") < _t4.find("SLIP_CHECK(3);")
      and _t4.count("led_dual") == 1,
      "v0.34b TIM4 reads led_dual once a pass; the second latch + shift happen only when it is set (one frame = the v0.33 pass)")
check("led_dual = 1;" in code(body("hostm_enter")) and "led_dual = 0;" in code(body("hostm_leave"))
      and code(SRC).count("led_dual = 1;") == 2 and "led_dual = 1;" in code(body("flm_begin")) and "led_dual" not in code(body("handle_events")),
      "v0.34b only ORC mode (and FL Studio mode; v0.51 no longer PAINT) switches the short slot on, and leaving switches it off: the sequencer runs the short pass")
check("_Static_assert(LED_COUNT == 232," in HWH and "#define CHAIN 29" in HW,
      "v0.34b the frame is built 8 LEDs per chain byte: 232 LEDs = 8 x 29, asserted")
_pt = code(body("paint"))
check("led_set(LED_CHANNEL, kb == 0 ? 5 : 0); led_set(LED_MIXER, kb == 1 ? 5 : 0);" in _pt and "led_set(LED_USER1, kb == 2 ? 5 : 0); led_set(LED_USER2, kb == 3 ? 5 : 0);" in _pt
      and "led_set(LED_CHANNEL, knob_page == 0 ? 5 : 0); led_set(LED_MIXER, knob_page == 1 ? 5 : 0);" in _pt
      and "led_set(LED_CHANNEL, uni_ed_kpage == 0 ? 5 : 0); led_set(LED_MIXER, uni_ed_kpage == 1 ? 5 : 0);" in _pt
      and not re.search(r"led_set\(LED_(CHANNEL|MIXER|USER1|USER2), [^;]*: 1\)", _pt)
      and "led_set(LED_NOTE_Y, mode == MODE_NOTE ? 7 : mode == MODE_CHORD ? (((ms_ticks / 300) & 1) ? 7 : 2) : mode == MODE_STEP && audition_on ? 4 : 1);" in _pt and "btn_set" not in code(SRC),
      "v0.34c of the four lights beside KNOB MODE only the selected one is lit (the rest OFF, not dim); the mode buttons keep their dim idle light")
# ---- v0.36 DAW mode (daw.c = the MCU / HUI translator, tested by daw_test.c) ----
_dp = code(body("daw_in_packet"))
_dv = code(body("dawm_event"))
check("if (!dawm) return;" not in _dp and "if (daw_byte(pkt[1 + i], &ev)) dawm_event(&ev);" in _dp
      and 0 <= _dv.find("dawm_lvl[ev->idx] = ev->val;") < _dv.find("if (!dawm) return;") < _dv.find("switch (ev->type)")
      and "daw_init(G.daw_proto % 3);" in code(body("main"))
      and "if (m->v == &G.daw_proto && *m->v != was) {" in code(body("menu_turn")) and "uint8_t was = *m->v;" in code(body("menu_turn")),
      "v0.36b the DAW port is decoded from boot, DAW mode or not (levels kept); the rows are only touched in DAW mode; v0.38b the protocol menu restarts the translator only on a real change")
check("if (daw_proto() != dawm_proto_seen) dawm_relock();" in _dp and _dp.find("dawm_event(&ev);") < _dp.find("dawm_relock();")
      and "dawm_rows(daw_proto() == DAW_HUI ? 8 : 9);" in code(body("dawm_relock")) and "case DE_LOCK:" not in _dv,
      "v0.38b the rows follow ANY lock (a ping or plain traffic too, not only a SysEx): HUI never keeps MCU's master row")
check("void daw_out(const uint8_t *m, int n) { daw_send(m, n); }" in code(SRC),
      "v0.36 daw.c's only way out is daw_send (cable 1 packets, never the sequencer's port)")
_sf2 = code(body("daw_set_fine"))
check(0 < _sf2.find("if (!ctl_daw_level(&daw, f, fine)) return;") < _sf2.find("daw_fader(f, daw.fine[f], ms_ticks);"),
      "v0.36 in DAW mode a row's new level goes to the DAW (touch + level), unchanged = nothing sent")
check("if (s.daw && edge) daw_channel(edge);" in code(body("scroll_faders")),
      "v0.36 in DAW mode SELECT scrolls the rows and, past the first / last, moves the DAW one track")
_de = code(body("dawm_events"))
check(_de.find("if (hm_exit(e, fire_held(IN_SHIFT)) || e == (IN_PATSONG | 0x80)) { dawm_leave(); return; }") >= 0
      and "if (dawm_view) dawm_press(idx, GRP[pad / 16] + (pad % 16) / 2);" in _de
      and "if (f < daw.n) fader_set(f, ((pad % 16) * 127 + 7) / 15);" in _de
      and "case IN_PLAY:   dawm_press(idx, DB_PLAY); break;" in _de and "case IN_STOP:   dawm_press(idx, DB_STOP); break;" in _de
      and "daw_tick(ms_ticks);" in _de and "midi_send" not in _de and "batch_add" not in _de,
      "v0.36 DAW mode's presses: SHIFT + BROWSER leaves; pads = buttons or fader taps; transport to the DAW; never a sequencer note")
check("daw_button(" not in _de and 0 < _de.find("if (!down) {") < _de.find("dawm_release(idx);") < _de.find("if (pad >= 0) {")
      and "if (daw_button(id, 1)) dawm_held[idx] = (uint8_t)(id + 1);" in code(SRC)
      and "if (dawm_held[idx]) { daw_button(dawm_held[idx] - 1, 0); dawm_held[idx] = 0; }" in code(SRC)
      and 0 <= code(body("dawm_leave")).find("for (int i = 0; i < IN_COUNT; i++) dawm_release(i);") < code(body("dawm_leave")).find("dawm = false;"),
      "v0.38b every DAW button's release goes to what its press sent (after a view change, a scroll, or leaving DAW mode)")
_dl = code(body("dawm_leave"))
check("daw_release_all();" in _dl and _dl.find("daw_release_all();") < _dl.find("dawm = false;") < _dl.find("go_back();"),
      "v0.36 leaving DAW mode lets every touched fader go first, then gives the Fire back")
_dn = code(body("dawm_enter"))
check("if (dawm || hostm || paintm) return;" in _dn and "live_release(pad);" in _dn and "daw_init(" not in _dn
      and 0 < _dn.find("dawm_names();") < _dn.find("ctl_daw_level(&daw, i, dawm_lvl[i]);") < _dn.find("dawm = true;") < _dn.find("daw_announce();"),
      "v0.36b DAW mode: never over ORC mode or PAINT; lets go of held notes; KEEPS what the DAW said (names, levels, lights), then introduces itself")
_bt = code(body("status_brief_tick"))
check('status_brief("DAW off");' in _dl and 'cat(status_line, "DAW off")' not in SRC
      and 'status_brief("paint off");' in code(body("paintm_leave")) and 'cat(status_line, "paint off")' not in SRC
      and "status_brief_tick();" in _mn and "if (!str_eq(status_line, brief_msg))" not in _bt
      and "if (brief_msg && str_eq(status_line, brief_msg)) { status_line[0] = 0; dirty = true; }" in _bt
      and "(int32_t)(ms_ticks - brief_until) < 0) return;" in _bt,
      "v0.37d 'DAW off' / 'paint off' clear themselves after BRIEF_MS, and only if no other message replaced them")
check('{"MCU/HUI/DAW", 0, MK_ACT,    0, 0, .act = menu_dawm_now},' in SRC and '{"DAW protocol",0, MK_ENUM,   3, &G.daw_proto, .names = NM_DAWP},' in SRC
      and "daw.c" in open(os.path.join(HERE, "Makefile")).read(),
      "v0.36 BROWSER > MCU/HUI/DAW / DAW protocol (auto, MCU, HUI; saved); daw.c is in the build")

# ---- v0.37 PAINT mode (paint.c = the rules, tested by paint_test.c) ----
_pa = code(body("paint"))
check(_pa.strip().split("\n")[2].strip() == "if (paintm && !pm_view) { pm_paint(); return; }",
      "v0.37 in PAINT mode paint() draws only the canvas / palette (nothing of the sequencer's lights)")
_re = code(body("render"))
check(0 < _re.find("if (paintm) { pm_screen(); return; }") < _re.find("pop_kind"),
      "v0.37 in PAINT mode the screen is PAINT mode's")
_pe = code(body("paintm_events"))
check(_pe.find("if (hm_exit(e, fire_held(IN_SHIFT))) { paintm_leave(); return; }") >= 0
      and "if (!down) continue;" in _pe
      and "if (fire_held(IN_SHIFT)) paint_cur = (uint8_t)paint_swatch(pad);" in _pe
      and "else paint_tap(paint_cv, pad, paint_cur);" in _pe
      and "midi_send" not in _pe and "batch_add" not in _pe,
      "v0.37 PAINT mode's pads: SHIFT + BROWSER leaves; SHIFT + pad picks, a pad paints / wipes (on the press); never a note")
check("if (idx == IN_ROWBTN[i]) r = i;" in _pe and "int a = paint_btn(&paint_b, r, down, ms_ticks, &s);" in _pe
      and "if (a == PB_LOAD) pm_load(s); else if (a == PB_SAVE) pm_save(s);" in _pe
      and "if (paint_btn_tick(&paint_b, ms_ticks, &s) == PB_SAVE) pm_save(s);" in _pe,
      "v0.37 the MUTE row buttons: tap = load, hold = save (also while still held)")
check("if (idx == IN_STOP && down && fire_held(IN_SHIFT) && !pm_view) { memset(paint_cv, 0, sizeof paint_cv);" in _pe,
      "v0.37 SHIFT + STOP clears the canvas")
_ps = code(body("pm_save"))
check(0 < _ps.find("store2_cancel(); saving_kind = -1;") < _ps.find("memcpy(paint_saved[s], paint_cv, PAINT_LEN);")
      and "paint_pend |= (uint8_t)(1u << s);" in _ps and "paint_has |= (uint8_t)(1u << s);" in _ps and "if (!save_run) { saver_start(); save_paint_only = G.autosave_off && !save_forced_run; }" in _ps,
      "v0.37 a save: a half-written copy of that slot is cancelled BEFORE its bytes change; then marked and the saver started")
_sp = code(body("saver_poll"))
check("save_paint_only = false;" in code(body("saver_start")) and "if (save_paint_only) p = PATTERNS;" in _sp
      and _sp.find("if (save_paint_only) p = PATTERNS;") < _sp.find("else if (global_dirty) kind = S2_KIND_GLOBAL;")
      and "if (kind < 0 && !save_paint_only)" in _sp
      and "if ((paint_pend || crash_pend) && !save_run) { saver_start(); save_paint_only = true; }" in code(body("main")),
      "v0.38b with AUTOSAVE off a painting saved by hand writes paintings only (never the sequencer's unsaved edits); a failed one retries alone")
_sv = code(body("saver_poll"))
check("for (p = 0; p < PAINT_SLOTS; p++) if (paint_pend >> p & 1) { kind = KIND_PAINT(p); break; }" in _sv
      and ": IS_KIND_PAINT(kind) ? store2_begin(kind, paint_saved[p], PAINT_LEN)" in _sv
      and "else if (IS_KIND_PAINT(kind)) paint_pend &= (uint8_t)~(1u << p);" in _sv
      and "else if (IS_KIND_PAINT(saving_kind)) paint_pend |= (uint8_t)(1u << (saving_kind - KIND_PAINT(0)));" in _sv,
      "v0.37 the saver writes a pending painting from its RAM copy; a failed write marks it pending again")
_ca = code(body("compact_all"))
_cp = code(open(os.path.join(HERE, "compact.c"), encoding="utf-8").read().replace("\r\n", "\n"))
check("batch, &paint_saved[0][0], paint_has," in _ca and "paint_pend = 0;" in _ca
      and "if (c->paint_has >> s & 1) ok = store2_append(CP_KIND_PAINT + s, c->paint + s * CP_PAINT_LEN, CP_PAINT_LEN);" in _cp,
      "v0.37 the save area's clean-up keeps the saved paintings (written from RAM)")
_ls = code(body("load_state"))
check("const uint8_t *r = store2_ptr(KIND_PAINT(ps), &len);" in _ls
      and "if (r && (len == PAINT_LEN || len == PAINT_LEN_V37)) {" in _ls and "if (len == PAINT_LEN) memcpy(paint_saved[ps], r, PAINT_LEN); else paint_convert(r, paint_saved[ps]);" in _ls
      and "paint_has |= (uint8_t)(1u << ps);" in _ls,
      "v0.37 boot reads the saved paintings (only records of the right length; v0.51 an older one is converted)")
_pn = code(body("paintm_enter"))
_pl = code(body("paintm_leave"))
check("if (paintm || hostm || dawm) return;" in _pn and "live_release(pad);" in _pn and "led_dual" not in _pn + _pl
      and "leds_clear();" in _pl and "dirty = true;" in _pl
      and "if (paintm || dawm) { hostm_say(); return; }" in code(body("hostm_enter"))
      and "if (dawm || hostm || paintm) return;" in code(body("dawm_enter")),
      "v0.37 PAINT mode: never over ORC / DAW mode (nor they over it); held notes let go; v0.38b ORC mode never over DAW mode")
_pp = code(body("pm_paint"))
check("if (pal) paint_pal(paint_cur);" in _pp and "int c = paint_get(paint_cv, pad);" in _pp and "c < 0 ? 0 : FAD_RGB[c][j]" in _pp,
      "v0.51 the canvas and its palette use the shared colour list")
_pt51 = code(body("paint"))
_pe51 = code(body("paintm_events"))
check("if (paintm && fire_held(IN_SHIFT)) paint_pal(paint_cur);" in _pt51 and "else if (pm_view) pm_color(pad);" in _pe51 and "if (pm_view) continue;" in _pe51
      and "back_here(); pm_view = false;" in _pn and "paintm = pm_view = false;" in _pl and "go_back();" in _pl
      and "pal_on" not in code(SRC),
      "v0.51 PAINT mode over a view: SHIFT = the palette over it, a tap colours, the paintings' buttons do nothing, leaving goes back (rules: nav_test.py)")
check("recol(UC_OTHER - key_class(key_root(), key_sc(), n), &R, &Gn, &B);" in code(body("paint_keys"))
      and "if (c < 8 && !(r < 2 && sh)) recol(chord_part(r, c), &R, &Gn, &B);" in code(body("paint_chord"))
      and "G.ui_col[UC_GRID + g] ? FAD_RGB[(G.ui_col[UC_GRID + g] - 1) & 15] : GRID_RGB[g];" in code(body("paint_drums")),
      "v0.51 the keyboard, CHORD's parts and the drum groups are drawn in their chosen colours")
check("TRACK_RGB" not in code(SRC) and "FAD_COL_NAME" not in code(SRC) and code(SRC).count("trk_rgb(") >= 6 and "pat_recolour" not in code(SRC)
      and "if (picker_on()) continue;" in code(body("handle_events")) and "if (f >= G.fad_n || k > 1) continue;" in code(body("handle_events")),
      "v0.51 one colour list; the knobs that used to turn a colour (PATTERN + 1, a fader's 3, the song editor's 1) are gone")
check("ctl_atan2(" in HW and "atan2f(" not in HW, "v0.51 the knobs' angle comes from ctl_atan2 (ctl_test)")
check('{"Paint",       0, MK_ACT,    0, 0, .act = menu_paint_now},' in SRC and "paint.c" in open(os.path.join(HERE, "Makefile")).read(),
      "v0.37 BROWSER > Paint; paint.c is in the build")
# ---- v0.39 the last crash kept in FLASH (kind 61): it survives unplugging ----
_mb = code(body("main"))
check(0 < _mb.find("crash_load(&crash_boot);") < _mb.find("store2_ptr(KIND_CRASH, &len);")
      and "have = have && f.magic == CRASH_REC_MAGIC;" in _mb
      and "if (!have || memcmp(&f, &now, sizeof now)) { crash_rec = now; crash_pend = true; saver_start(); save_paint_only = true; }" in _mb
      and "} else if (have && f.w[0] == 1) memcpy(&crash_boot.valid, f.w, sizeof f.w);" in _mb,
      "v0.39 boot: a crash in the registers flash lacks is copied there (alone); none in the registers + one in flash = flash's is on record")
_sp2 = code(body("saver_poll"))
check(0 < _sp2.find("kind = KIND_PAINT(p); break; }") < _sp2.find("if (kind < 0 && crash_pend) kind = KIND_CRASH;")
      and "kind == KIND_CRASH ? store2_begin(kind, &crash_rec, sizeof crash_rec)" in _sp2
      and "else if (kind == KIND_CRASH) crash_pend = false;" in _sp2 and "else if (saving_kind == KIND_CRASH) crash_pend = true;" in _sp2
      and "if ((paint_pend || crash_pend) && !save_run) { saver_start(); save_paint_only = true; }" in code(body("main")),
      "v0.39 the saver writes the crash record (after paintings, also in a paintings-only run); a failed write retries")
_cc = case_text("HC_CRASH")
check(0 < _cc.find("memset(&crash_boot, 0, sizeof crash_boot);") < _cc.find("if (crash_rec.w[0]) {")
      and _cc.find("store2_cancel(); saving_kind = -1;") < _cc.find("memset(crash_rec.w, 0, sizeof crash_rec.w); crash_rec.magic = CRASH_REC_MAGIC; crash_pend = true;"),
      "v0.39 06 01 clears flash's copy too (a half-written one is cancelled before its bytes change)")
check("crash_rec.w[0] ? (const void *)&crash_rec : 0}" in code(body("compact_all"))
      and "crash_pend = false; }" in code(body("compact_all")),
      "v0.39 the clean-up keeps the crash record (only a real one, not a cleared one)")
# ── v0.39m: MIDI IN recording (GitHub issue 3) ──
_mt = code(body("midi_task"))
check("if ((pkt[0] & 0xF) == 0x9) record_in(pkt[1] & 0xF, pkt[2], pkt[3], now);" in _mt
      and _mt.find("daw_in_packet(pkt); continue;") < _mt.find("record_in("),
      "v0.39m a note-on on the seq port goes to record_in; the DAW port's never do (its check comes first)")
_ri = code(body("record_in"))
check(_ri.startswith("static void record_in(") and "if (!rec_arm || !vel || note > 127 || ch0 > 15) return;" in _ri
      and not re.search(r"midi_send|batch_add", _ri),
      "v0.39m record_in does nothing unless REC is armed and the velocity is not 0; it plays / echoes nothing")
check(_ri.find("drum_track_for(note, c)") < _ri.find("tchan(kb_track()) == c") < _ri.find("for (int i = DTRACKS; i < DTRACKS + MTRACKS")
      < _ri.find("record_step(t, note, lv, vel, now, REC_KEY_MIDI(ch0, note))") < _ri.find("record_hit(note, c, lv, vel, now);")
      and "int lv = vel < 80 ? LV_SOFT : vel < 114 ? LV_NORMAL : LV_ACCENT;" in _ri,
      "v0.39m order: a drum track on that note + channel, the NOTE keyboard's track, any melodic track on the channel, else record_hit claims an unused drum track")
check("int t = drum_track_for(note, chan1);" in code(body("record_hit")),
      "v0.39m record_hit (the pads) and record_in share one drum-track match (drum_track_for)")
# ── v0.39s: memory slimming (the 2026-11-30 memory audit) ──
check("static global_t G_saved;" not in SRC and "if (global_dirty && g_sum(&G) == G_saved_sum) global_dirty = false;" in SRC
      and code(SRC).count("G_saved_sum = g_sum(&") == 3 and "for (uint32_t i = 0; i < sizeof *g; i++) { h ^= b[i]; h *= 16777619u; }" in code(body("g_sum")),
      "v0.39s skipping an identical settings save compares a checksum (FNV-1a) set at all three places the copy was")
check("_Static_assert(sizeof offs[0] == 8 && sizeof ratq[0] == 12" in SRC and "static struct { uint32_t at_us; uint8_t note, chan; bool live; uint8_t tk1; } offs[NOFFS];" in SRC
      and "static struct { uint32_t at_us, gate_us; uint8_t note, chan, vel, tk1; } ratq[NRATQ];" in SRC
      and "add_off(notes[i], ch, now + gate, (uint8_t)(t + 1));" in code(body("play_track")) and "ratq[q].tk1 = (uint8_t)(t + 1);" in code(body("play_track"))
      and "add_off(ratq[i].note, ratq[i].chan, now + ratq[i].gate_us, ratq[i].tk1);" in code(SRC) and ".live" not in "".join(re.findall(r"ratq\[\w+\]\.\w+", code(SRC))),
      "v0.39s the note-off and ratchet queues stay packed (32-bit times first); v0.41 each entry knows its track (tk1, in the spare byte)")
check("strcmp(" not in code(SRC) and "while (*a && *a == *b) { a++; b++; } return *a == *b;" in code(body("str_eq")),
      "v0.39s no strcmp in main.c (newlib's costs 734 bytes of flash): str_eq")
# ── v0.39f: FL Studio mode (a stock Fire for FL Studio's own script) ──
_mainf = code(body("main"))
check(0 < _mainf.find("load_state();") < _mainf.find("bool other = fire_held(IN_BROWSER);")
      < _mainf.find("usb_ident = (uint8_t)(start_as_boot ^ (other ? 1u : 0u));") < _mainf.find("tusb_init(0, &dev_init);")
      and "start_as_boot = (uint8_t)(G.start_as & 1);" in _mainf and "flm = usb_ident == USB_FL;" in _mainf
      and _mainf.count("tusb_init(") == 1 and "while (ms_ticks - t0 < 60) IWDG->KR = 0xAAAA;" in _mainf,
      "v0.39f the identity is decided from the saved Start as (BROWSER held at plug-in = the other one) BEFORE USB starts")
check("if (flm) flm_begin();" in _mainf and _mainf.find("tusb_init(0, &dev_init);") < _mainf.find("if (flm) flm_begin();")
      and "if (flm || hostm) akai_events();" in _mainf
      and "if (dirty && !hostm && !flm) paint();" in _mainf and "if (hostm || flm) { if (hostm_flush && oled_flush()) hostm_flush = false; }" in _mainf,
      "v0.39f FL Studio mode owns the presses (akai_events), the lights and the screen (FL's bitmap, never the sequencer's)")
_mtk = code(body("midi_task"))
_fb = _mtk[_mtk.find("if (flm) {"):]
check(0 < _mtk.find("if (flm) {") < _mtk.find("fader_follow(") < _mtk.find("record_in(")
      and "if (cin == 0xB) hm_cc(pkt[2], pkt[3]);" in _fb and "else if (cin >= 0x4 && cin <= 0x7)" in _fb
      and _fb.find("continue;") < _fb.find("fader_follow("),
      "v0.39f in FL Studio mode only light CCs + SysEx get in: no clock, transport, notes (MIDI-in REC) or fader CCs reach the sequencer")
_fe = code(body("akai_events"))
check("if (hm_fl_input(e, m)) out(m[0], m[1], m[2]);" in _fe and "flm ? flm_send3 : host3_send" in _fe
      and _fe.find("if (!flm) {") < _fe.find("hm_exit") and "if (!flm && hostm_kept && hm_quiet(" in _fe,
      "v0.39f FL Studio mode: presses go out as Akai's notes, knobs / SELECT as CC 10-13 / 76 on its one port; no way out mid-session, no keep-alive (both host-mode only)")
_hc = code(body("host_cmd"))
_ok = code(body("flm_host_ok"))
check(_hc.find("if (flm && !flm_host_ok((uint8_t)h.cmd)) return;") < _hc.find("switch (h.cmd)") and "if (flm && !flm_host_ok" in _hc
      and all(c in _ok for c in ("HC_HELLO", "HC_CRASH", "HC_STATUS", "HC_PEEK", "HC_INPUT"))
      and not any(c in _ok for c in ("HC_HOSTM", "HC_QUEUE", "HC_UBEGIN", "HC_DAWN", "HC_BARS", "HC_GAMMA")),
      "v0.39f our SysEx in FL Studio mode: read-only / test commands only, nothing that takes the Fire from FL")
check('{"Start as",    0, MK_ENUM,   2, &G.start_as, .names = NM_STARTAS},' in SRC
      and 'static const char *const NM_STARTAS[2] = {"FLAME", "FL Studio"};' in SRC
      and "if (menu_edit) { menu_edit = false; menu_edit_done(menu_it(menu_sel)); }" in code(SRC)   # menu_back / menu_push: a comment before
      and "else { menu_edit = !menu_edit; if (!menu_edit) menu_edit_done(m); }" in code(SRC)       # their brace hides them from body()
      and "if (G.start_as != start_as_boot) { save_force = true; edited_global(); start_as_boot = G.start_as; }" in code(body("menu_edit_done"))
      and "ident_restart = G.start_as != usb_ident;" in code(body("menu_edit_done"))
      and "if (ident_restart && !unsaved() && !global_dirty) NVIC_SystemReset();" in _mainf,
      "v0.39f BROWSER > Start as: a new default is saved; a choice that is not the identity RUNNING now restarts the Fire (v0.39g)")
check(".idVendor           = 0x09E8," in USBD and ".idProduct          = 0x0043," in USBD and '"FL STUDIO FIRE",' in USBD
      and "return (uint8_t const *)(usb_ident == USB_FL ? &desc_device_fl : &desc_device);" in USBD
      and "return usb_ident == USB_FL ? desc_configuration_fl : desc_configuration;" in USBD
      and "TUD_MIDI_DESC_HEAD(ITF_NUM_MIDI, 0, 1)," in USBD and ".idVendor           = 0x1209," in USBD,
      "v0.39f USB: FL Studio mode = Akai's ID 09e8:0043, 'FL STUDIO FIRE', one port; FLAME keeps 1209:0001 + two ports")

# ---- v0.40: solo, mute timing, MUTE / CHORD modes, the key page (keys.c holds the rules, keys_test checks them) ----
_C4 = code(SRC); _ev4 = code(body("handle_events"))
check("static inline bool muted(int t) { return solo_v ? !((solo_v | mom_v) >> t & 1) : mute_bit(t); }" in _C4
      and "if (mute_bit(t)) toggle_mute(t);" in code(body("record_hit")) and "muted(t)) toggle_mute" not in _C4,
      "v0.40 what plays: a solo wins over the mutes (which stay underneath); a recorded hit unmutes a claimed track by its own mute bit")
_ps4 = code(body("play_step"))
check(0 <= _ps4.find("mute_apply(g);") < _ps4.find("int was_pat = CURPAT;") and "if (!(playing || ext_playing)) mute_apply(0);" in _ev4
      and "if (!(pend_flip || pend_solo_set) || !mute_due(G.mute_timing % MT_N, g)) return;" in code(body("mute_apply")),
      "v0.40 queued mutes land on their beat / bar before that step plays, and at once while stopped")
check("if (mutes_wait()) { pend_flip ^= 1u << t; dirty = true; return; }" in code(body("mute_flip")) and "toggle_mute(t); touched_global();" in code(body("mute_flip"))
      and "return (playing || ext_playing) && G.mute_timing % MT_N != MT_NOW;" in code(body("mutes_wait"))
      and "if (mutes_wait()) { pend_solo = v; pend_solo_set = v != solo_v; }" in code(body("solo_to")),
      "v0.40 mute / solo requests: queued only while playing with a timing, else at once (and saved: the mute bits)")
_mr = _ev4[_ev4.find("if (row >= 0 && mode == MODE_MUTE) {"):]
check(0 <= _ev4.find("if (row >= 0 && mode == MODE_MUTE) {") < _ev4.find("int m = ctl_row_press(")
      and re.search(r"if \(row == 0\) mute_all\(false\);[^\n]*\n\s*else if \(row == 1\) mute_all\(true\);[^\n]*\n\s*"
                    r"else if \(row == 3\) \{ G\.mute_timing = \(uint8_t\)\(\(G\.mute_timing \+ 1\) % MT_N\); touched_global\(\); \}\s*dirty = true;", _mr) is not None
      and "IN_SHIFT" not in _mr[:_mr.find("dirty = true;")],
      "v0.43 MUTE mode rows (the owner, no SHIFT): 1 = clear (unmute + unsolo), 2 = mute all, each again = back; 4 = timing; 3 nothing")
_mp = _ev4[_ev4.find("if (pad >= 0 && mode == MODE_MUTE) {"):_ev4.find("if (pad >= 0 && mode == MODE_CHORD) {")]
check(re.search(r"if \(fire_held\(IN_ALT\)\) \{ mgrp_set\(G\.mgrp, i, mgrp_get\(G\.mgrp, i\) == cg_cur \? 0 : cg_cur\); edited_global\(\); \}\s*"
                r"else if \(fire_held\(IN_SHIFT\)\) solo_to\(!sv \? b : \(sv & b\) \? 0 : sv \| b\);\s*"
                r"else if \(sv & b\) solo_to\(sv & ~b\);\s*else if \(sv\) mom_v \|= b;\s*else mute_flip\(t\);", _mp) is not None
      and "uint32_t sv = solo_next(), b = 1u << t;" in _mp and "int t = vtrack(i);" in _mp,
      "v0.41 MUTE track pads: ALT = choke group in / out; SHIFT = solo it / add it / (a soloed one) end the solo; a soloed one tapped leaves; during a solo a held track is heard; else mute")
check(re.search(r"if \(!down\) \{\s*if \(i >= 0 && \(mom_v >> vtrack\(i\) & 1\)\) \{ mom_v &= ~\(1u << vtrack\(i\)\); dirty = true; \}\s*continue;\s*\}", _mp) is not None
      and re.search(r"bool ch = fire_held\(IN_PATSONG\);\s*if \(ch\) ps_used = true;\s*launch\(p, ch \? 1 : fire_held\(IN_ALT\) \? 2 : 0\); continue;", _mp) is not None
      and "mute_group_pad" not in _C4 and "mg_held" not in _C4,
      "v0.41 a track held during a solo goes back out when let go; pattern pads: tap / SHIFT (chain) / ALT (at once); the old group pads are gone")
check("n = chord_pad_notes(pc2, nt); t = kb_track();" in _ev4 and "for (int i = 0; i < n; i++) midi_send3((uint8_t)(0x90 | ch), nt[i], vel);" in _ev4
      and "if (rec_arm) for (int i = 0; i < n; i++) record_step(t, nt[i], lv, 0, now, (uint16_t)(pad + 1));" in _ev4
      and "live[pad].n3 = (uint8_t)(n > 2 ? nt[2] + 1 : 0); live[pad].n4 = (uint8_t)(n > 3 ? nt[3] + 1 : 0); live[pad].on = true;" in _ev4
      and "key_triad(base, sc, p, out);" in code(body("chord_pad_notes")),
      "v0.40 a chord pad plays every note of its chord, records them onto one step, and its release ends them all")
_sl = _ev4[_ev4.find("if (pad >= 0 && !down && mode == MODE_CHORD && slot_held >= 0 && pad == 2 * 16 + (slot_held - CH_DIATONIC)) {"):_ev4.find("if (pad >= 0 && !down && live[pad].on)")]
check(_sl and re.search(r"if \(slot_cap_n\) \{\s*uint8_t s4\[4\]; int si = slot_held - CH_DIATONIC;\s*cslot_make\(slot_cap, slot_cap_n, s4\);\s*memcpy\(G\.cslot\[si\], s4, 3\); G\.cslot4\[si\] = s4\[3\]; edited_global\(\);", _sl) is not None
      and "slot_held = -1;" in _sl and "if (slot_held >= 0 && slot_cap_n < 4) slot_cap[slot_cap_n++] = nt[0];" in _ev4
      and "if (pc2 >= CH_DIATONIC) { slot_held = pc2; slot_cap_n = 0; }" in _ev4,
      "v0.40 a user chord slot: keys played while it is held are saved into it when it is let go (nothing played = unchanged)")
check(re.search(r"if \(pc2 >= CH_DIATONIC && fire_held\(IN_SHIFT\)\) \{\s*slot_clr = c; slot_clr_ms = ms_ticks;", _ev4) is not None
      and "if (mode != MODE_CHORD || !fire_held(IN_SHIFT) || !fire_held(pad_of_input(2 * 16 + slot_clr))) slot_clr = -1;" in _ev4
      and re.search(r"else if \(ctl_held_long\(slot_clr_ms, ms_ticks\)\) \{\s*memset\(G\.cslot\[slot_clr\], 0, 3\); G\.cslot4\[slot_clr\] = 0; edited_global\(\);", _ev4) is not None
      and code(SRC).count("memset(G.cslot[") == 1,
      "v0.51b SHIFT + a user chord slot clears it only once both were held 0.4 s (a slip while playing 7ths wiped it)")
check("n = fire_held(IN_SHIFT) && out[3] < 127 ? 4 : 3;" in code(body("chord_pad_notes")),
      "v0.51b SHIFT + a triad pad = the same chord with the scale's own 7th")
_cq = code(body("chord_pad_notes"))
check(0 <= _cq.find("chord_q = key_quality(out);") < _cq.find("G.ch_inv % 4") and "int q = chord_q;" in code(body("chord_part"))
      and "int q = chord_q, k = live[pad].on ? 7 : 3;" in code(body("paint_chord")) and code(SRC).count("key_quality(") == 1,
      "v0.51b a chord pad's colour is its quality before the inversion (inverted major / minor chords showed as diminished)")
_cp = _ev4[_ev4.find("if (pad >= 0 && mode == MODE_CHORD) {"):_ev4.find("if (pad >= 0 && mode == MODE_UNI) {")]
check(re.search(r"\} else if \(r < 2 && fire_held\(IN_SHIFT\)\) \{\s*int i = r == 1 \? c : 8 \+ c;\s*if \(i < KEY_SCALES\) \{ G\.key_scale = \(uint8_t\)\(i \+ 1\);", _cp) is not None
      and "int o2 = ch_oct() + (c == 7 ? 1 : -1);" in _cp and "G.ch_oct = (uint8_t)((o2 < -3 ? -3 : o2 > 3 ? 3 : o2) + 8);" in _cp
      and "G.ch_inv = (uint8_t)((G.ch_inv + 1) % 4);" in _cp
      and "int pc = r == 0 ? PIANO_BLACK[c] : PIANO_WHITE[c];" in _cp and "G.key_root = (uint8_t)pc; G.root_hi = (uint8_t)(r == 1 && c == 7);" in _cp
      and _cp.find("if (c >= 8) {") < _cp.find("} else if (r < 2 && fire_held(IN_SHIFT)) {") < _cp.find("} else if (r < 2) {")
      and "PIANO_BLACK[8] = {-1, 1, 3, -1, 6, 8, 10, -1};" in SRC and "PIANO_WHITE[8] = {0, 2, 4, 5, 7, 9, 11, 0};" in SRC
      and "return G.key_scale ? (G.key_scale - 1) % KEY_SCALES : KEY_DEFAULT_SCALE;" in code(body("key_sc")),
      "v0.44 CHORD left half: the piano = the key's root (the high C: chord pads an octave up), SHIFT + it = the 16 scales; the black row's gaps = octave down / inversion / octave up")
check("return key_grid_note(0, 4, kb_base(), key_root(), key_sc(), r, c, VIEW_ROWS);" in code(body("kb_note"))
      and re.search(r"int kn = kb_note\(r, c\);\s*if \(kn < 0\) continue;\s*note = \(uint8_t\)kn;", _ev4) is not None
      and "if (n < 0) {}" in code(body("paint_keys")),
      "v0.44 NOTE = one fixed layout: chromatic rows a 4th apart (bass strings) from the key's root; a pad with no note plays and lights nothing")
_gc4 = code(SRC); _ge4 = _gc4.find("} global_t;"); _gt4 = _gc4[_gc4.rfind("typedef struct", 0, _ge4):_ge4]
_ord = ["uint8_t uni_page, uni_bank;", "uint8_t key_root;", "uint8_t key_scale;", "uint8_t note_layout;", "uint8_t mute_timing;",
        "uint8_t crow_trk[4];", "uint8_t crow_oct[4];", "uint8_t cslot[CH_SLOTS][3];", "uint8_t mgrp[16];", "uint8_t pad_vel;", "uint8_t cslot4[CH_SLOTS];", "uint8_t ch_oct;", "uint8_t ch_inv;", "uint8_t root_hi;", "uint8_t grid_chan2[4];", "uint8_t grid_base2[4];", "uint8_t song_cur;", "uint8_t songx_pat[7][16];", "uint8_t songx_rep[7][16];", "uint8_t bank_view[4];"]
_pos = [_gt4.find(x) for x in _ord]
check(all(x >= 0 for x in _pos) and _pos == sorted(_pos) and _gt4.rstrip().endswith("uint8_t ui_col[20];") and _gt4.find("trk_col[TRACKS];") > _gt4.find("bank_view[4];") > 0 and "sizeof(global_t) == 920" in SRC
      and "uint8_t song_on;" in _gt4 and "uint8_t song_pat[16];" in _gt4 and "uint8_t song_rep[16];" in _gt4,
      "v0.40 the new settings are APPENDED after uni_page / uni_bank (an older save zero-fills them), 52 bytes: 568 -> 620; v0.42 pad_vel in the tail padding (still 620), the song bytes kept in place; v0.43 + the slots' 4th notes (628); v0.44 + CHORD's octave / inversion / high C (632); v0.45 + drum groups 5-8 (640); v0.46 + songs 2-8 (864); v0.47 + the STEP banks' track bookmarks (868)")
check("if (row >= 0 && (mode == MODE_NOTE || mode == MODE_DRUM || mode == MODE_CHORD)) continue;" in _ev4
      and 0 <= _ev4.find("mode == MODE_CHORD)) continue;") < _ev4.find("int m = ctl_row_press(")
      and "if (m != MODE_CHORD) slot_held = -1;" in code(body("set_mode")) and "crow_held" not in code(SRC),
      "v0.48 CHORD mode: the row buttons do nothing (never a mute); leaving CHORD lets go of a held slot")

_kp = code(body("paint_keyset"))
_pc = code(body("paint_chord"))
check("int k = (c == 7 && off > 0) || (c == 0 && off < 0) ? 3 + 2 * (off < 0 ? -off : off) : 2;" in _pc and "Gn = B = k > 7 ? 7 : k;" in _pc
      and "Gn = IG[G.ch_inv % 4][0]; R = B = IG[G.ch_inv % 4][1];" in _pc
      and "else if (G.cslot[c][0]) { int k = live[pad].on ? 7 : 4; Gn = k; B = (k * 5 + 6) / 7; }" in _pc and "else { R = 1; B = 2; }" in _pc
      and "if (q == KQ_MAJ) { R = k; Gn = (k + 1) / 2; } else if (q == KQ_MIN) { B = k; Gn = k / 3; } else { R = k; Gn = k / 3; B = k / 3; }" in _pc
      and "int k = kbd_deg(c) % len == 0 && !(alt && cpick != r + 1) ? 5 : 1;" in _pc and "trk_rgb(crow_track(r))" in _pc,
      "v0.44 CHORD lights (the owner's colours): octave pads yellow (brighter per octave), inversion light -> dark green, slots dark purple / teal, triads amber / blue / dusty rose, keyboards their track's colour with the root brighter")
check("for (int k = 0; k < (n > 1 ? G.ch_inv % 4 : 0); k++) {" in code(body("chord_pad_notes")) and "if (out[lo] + 12 <= 127) out[lo] = (uint8_t)(out[lo] + 12);" in code(body("chord_pad_notes"))
      and "int sc = key_sc(), len = key_len(sc), base = key_base(key_root(), 59) + 12 * ch_oct() + (G.root_hi ? 12 : 0);" in code(body("chord_pad_notes"))
      and "return key_deg_note(key_base(key_root(), crow_base(k) + 11), key_sc(), d);" in code(body("kbd_note")),
      "v0.44 the chord pads follow their octave, the high C and the inversion (lowest note up an octave per step); a keyboard row = the scale's degrees from the root, on past the octave")
_rd = code(body("render")); _mu = _rd[_rd.find("} else if (mode == MODE_MUTE) {"):_rd.find("} else if (mode == MODE_FADER && held_row >= 0")]
check('const char *L[4] = {"1 clear (+ back)", "2 mute all (+ back)", cl, tl};' in _mu
      and 'cat(cat(tl, "4 timing: "), TM[G.mute_timing % MT_N]);' in _mu and "scr_lines(L);" in _mu
      and "draw_text(" not in _mu and "if (fire_held(IN_ALT)) {" in _mu and 'o = cat(buf, "choke group "); cat_int(o, cg_cur);' in _mu
      and "for (int k = 0; k < chain_n && o - cl < 16; k++)" in _mu,
      "v0.43 MUTE screen: row 1 (clear), row 2 (mute all), the chain (or how to make one), row 4's timing; ALT held = the choke group's help")
# ---- v0.41 MUTE mode: choke groups, chains, the launcher, mute all ----
_ps41 = code(body("play_step")) + code(body("play_track")); _ch41 = code(body("choke"))
check(0 <= _ps41.find("if (!nn) { held_since[t] = g; return; }") < _ps41.find("choke(t);") < _ps41.find("add_off(notes[i], ch, now + gate")
      and "if (u == t || mgrp_get(G.mgrp, trk_disp(u)) != gi) continue;" in _ch41 and "int gi = mgrp_get(G.mgrp, trk_disp(t));" in _ch41
      and "if (offs[i].live && offs[i].tk1 == u + 1) { batch_add((uint8_t)(0x80 | offs[i].chan), offs[i].note, 0); offs[i].live = false; }" in _ch41
      and "if (held_notes[u].n) play_release(&held_notes[u], &OUT);" in _ch41 and "if (ratq[i].tk1 == u + 1) ratq[i].tk1 = 0;" in _ch41
      and "static inline int trk_disp(int t) { return t < DTRACKS ? t : t < DTRACKS + MTRACKS ? t + XTRACKS : t - MTRACKS; }" in _C4
      and all((lambda t: t if t < 16 else t + 8 if t < 24 else t - 8)(i if i < 16 else i + 8 if i < 24 else i - 8) == i for i in range(32)),
      "v0.41 choke groups: a track's NEW note (not a TIE hold) ends the other group tracks' gates, holds and later ratchets; trk_disp = vtrack's inverse")
_la = code(body("launch"))
check(0 <= _ps41.find("if (g % PAGE == 0 && queued_pat >= 0)") < _ps41.find("else if (g % PAGE == 0 && chain_n) {")
      and "if (chain_left <= 0) { chain_i = (chain_i + 1) % chain_n; CURPAT = chain[chain_i]; chain_left = pat_bars(CURPAT); touched_global(); }" in _ps41
      and re.search(r"touched_global\(\); \}\s*chain_left--;\s*\}", _ps41) is not None
      and "if (run) { chain_i = -1; chain_left = 0; } else { chain_i = 0; CURPAT = (uint8_t)p; chain_left = pat_bars(p); }" in _la
      and "if (run && how == 0) queued_pat = p == CURPAT ? -1 : p;" in _la and "chain_n = 0;" in _la
      and "for (int t = 0; t < TRACKS; t++) if (tlen(p, t) > m && steps_track_used(p, t)) m = tlen(p, t);" in code(body("pat_bars")),
      "v0.41 launcher: tap = at the bar, ALT = at once (step position carries on), SHIFT = chained, each for its longest track's bars, looping")
check("if (!copy) chain_n = 0;" in code(body("pattern_step")) and "picker_sel = p; picker_used = true; chain_n = 0;" in _ev4
      and "if (r != CQ_REFUSE) { dirty = true; chain_n = 0;" in code(SRC),
      "v0.41 PATTERN up / down, the picker and the host's 0D end a chain (one way of picking at a time)")
# ---- v0.42: PATTERN/SONG = tap tempo + info / mapping; pad velocity ----
_ev42 = code(body("handle_events"))
_kf = code(body("kb_fn_step"))
check("int f = kb_fn(c, b, k), i = f == KB_SWING ? 0 : f == KB_TEMPO ? 1 : f == KB_PADVEL ? 2 : f + 2;" in _kf
      and "*kc_fn(c, b, k) = (uint8_t)(i == 0 ? KB_SWING : i == 1 ? KB_TEMPO : i == 2 ? KB_PADVEL : i - 2);" in _kf and "i = i < 0 ? 0 : i > 129 ? 129 : i;" in _kf
      and "if (f >= 1 && f <= KB_PADVEL) return f;" in code(body("kb_fn")) and "case MK_KFN: kb_fn_step(menu_kc, b, menu_knob, d, big); return;" in code(SRC),
      "v0.42 a knob's list: swing, tempo, pad velocity, CC 1-127 (BROWSER > Knobs and mapping share kb_fn_step)")
check("#define LIVE_VEL pad_velocity()" in SRC and "return G.pad_vel >= 1 && G.pad_vel <= 127 ? G.pad_vel : 100;" in SRC
      and "G.pad_vel = (uint8_t)(x < 1 ? 1 : x > 127 ? 127 : x);" in _ev42 and "case MK_PADVEL: { int x = pad_velocity() + d * big;" in code(SRC)
      and '{"Pad velocity", 2, MK_PADVEL, 0, 0, {0}},' in SRC,
      "v0.42 the live pads' velocity: BROWSER > Playing and a knob function set the same saved byte (0 = 100); SHIFT stays the accent")
check("led_set(LED_PATSONG_G, G.song_on ? 7 : 0);" in code(body("paint"))
      and "led_set(LED_PATSONG_Y, dawm ? (((ms_ticks / 300) & 1) ? 7 : 2) : song_edit ? 7 : 0);" in code(body("paint")),
      "v0.45 PATTERN/SONG's lights: green = song mode on; yellow = the song editor, blinking = DAW mode (v0.51)")
_e45 = code(body("handle_events"))
check("static inline int grid_at(int c) { return dpage * 4 + c / 4; }" in SRC and code(SRC).count("grid_at(c)") >= 3
      and "dpage = idx == IN_GRID_R ? 1 : 0;" in _e45 and "if (grid_sel / 4 != dpage) grid_sel = dpage * 4 + (grid_sel & 3);" in _e45
      and "return g < 4 ? &G.grid_chan[g] : &G.grid_chan2[(g - 4) & 3];" in SRC and "*grid_chan_p(g) = (uint8_t)" in _e45 and "*grid_base_p(g) = (uint8_t)" in _e45
      and "GRID_DEF_CHAN[8] = {10, 1, 2, 3, 4, 5, 6, 7};" in SRC,
      "v0.45 DRUM: 8 groups, 4 on the pads (GRID left / right = groups 1-4 / 5-8); groups 5-8 have their own saved channel + pad 1 note")
check('if (fire_held(IN_SHIFT)) { accent_on = !accent_on; status_brief(accent_on ? "accent on" : "accent off"); break; }' in _e45
      and code(SRC).count("uint8_t vel = accent_on ? LIVE_ACCENT : LIVE_VEL,") == 2 and "fire_held(IN_SHIFT) ? LIVE_ACCENT" not in code(SRC)
      and "steps_set(CURPAT, t, s, accent_on ? LV_ACCENT : LV_NORMAL," in _e45
      and "led_set(LED_STEP_Y, accent_on ? (((ms_ticks / 150) & 1) ? 7 : 0)" in code(body("paint")),
      "v0.45 SHIFT + STEP (the printed ACCENT) = accent mode: live pads play 127 and new steps go in as accents (it replaces SHIFT + pad); STEP blinks fast")
check("int nn = kbd_note(r, kbd_deg(c));" in _e45 and "nt[0] = (uint8_t)nn; n = 1; t = crow_track(r);" in _e45
      and "static inline int kbd_deg(int c) { return c - 8; }" in SRC and "#define CROWS 4" in SRC
      and "CROW_OCT_DEF[4] = {5, 4, 3, 2};" in SRC
      and "static void kbd_oct_step(int kb, int d) { int o = (G.crow_oct[kb] ? G.crow_oct[kb] - 1 : CROW_OCT_DEF[kb]) + d;" in SRC,
      "v0.48 CHORD right half = 4 keyboards, one per row (degrees 1-8), each its own track + octave (C5 on top .. C2)")
_ce = code(_e45)
check("if (fire_held(IN_ALT)) { cpick = c >= 8 ? r + 1 : 0; pick_on = true; dirty = true; continue; }" in _ce
      and "if (mode == MODE_DRUM && fire_held(IN_ALT)) { grid_sel = grid_at(c); pick_on = true; dirty = true; continue; }" in _ce
      and "if (pick_on) { pick_on = false; status_brief(\"done\"); dirty = true; }" in _ce
      and "pick_on = false;" in code(body("set_mode"))
      and "bool editing = fire_held(IN_ALT) || pick_on;" in code(body("paint_drums")) and "alt = fire_held(IN_ALT) || pick_on;" in code(body("paint_chord"))
      and _ce.find("cpick = c >= 8 ? r + 1 : 0;") < _ce.find("int nn = kbd_note(r, kbd_deg(c));")
      and "if (fire_held(IN_ALT) || pick_on) { mchan_step(cpick ? crow_track(cpick - 1) : kb_track(), d); edited_global(); }" in _ce
      and "if (mode == MODE_CHORD && (fire_held(IN_ALT) || pick_on)) {" in _ce and "if (cpick) kbd_oct_step(cpick - 1, s1); else ch_oct_step(s1);" in _ce
      and _ce.find("} else if (mode == MODE_CHORD) {") < _ce.find("} else if (mode == MODE_NOTE && fire_held(IN_ALT)) {") < _ce.rfind("} else if (mode == MODE_NOTE) {")
      and re.search(r"else if \(mode == MODE_NOTE\) \{[^\n]*\n\s*int k = G\.kb_track % MTRACKS \+ d;\s*G\.kb_track = \(uint8_t\)", _ce) is not None
      and re.search(r"else if \(mode == MODE_NOTE && fire_held\(IN_ALT\)\) \{[^\n]*\n\s*int t = kb_track\(\), c = tchan\(t\) \+ d;\s*G\.m_chan\[t - DTRACKS\] = \(uint8_t\)\(c < 1 \? 1 : c > 16 \? 16 : c\);", _ce) is not None
      and "int c = grid_chan(grid_sel) + d; *grid_chan_p(grid_sel) = (uint8_t)(c < 1 ? 1 : c > 16 ? 16 : c); edited_global();" in _ce
      and _ce.find("} else if (mode == MODE_DRUM && (fire_held(IN_ALT) || pick_on)) {") < _ce.find("scroll_tracks(d);"),
      "v0.48 CHORD: ALT + tap picks a keyboard (right half) or the chords (left; nothing plays) and it stays picked (pads dimmed) until SELECT is pushed or the mode changes: SELECT = its channel, GRID = its octave; NOTE (v0.49b, back as before v0.45): SELECT = track, ALT + SELECT = channel; DRUM: ALT + SELECT = the picked group's channel")
check("if (p > len || (p == len && len > 7)) return 0;" in code(body("chord_pad_notes")) and "key_triad(base, sc, p, out);" in code(body("chord_pad_notes"))
      and "if (!chord_pad_notes(c, nt)) { pad_rgb(r, c, 0, 0, 0);" in code(body("paint_chord")),
      "v0.45 the triad row follows the scale: pads 1..len its chords, the next = I an octave up, the rest dark (a 5-note scale's pad 6 was = pad 8)")
_pf = code(body("pattern_for_step"))
check("if (chain_n && chain_left <= 0) return chain[(chain_i + 1) % chain_n];" in _pf and _pf.find("if (queued_pat >= 0) return queued_pat;") < _pf.find("chain_n"),
      "v0.42 the pattern about to play knows a chain's next entry (REC at a chain's bar change records into the right pattern)")
check("static int crow_track(int r) { return G.crow_trk[r] ? DTRACKS + (G.crow_trk[r] - 1) % MTRACKS : DTRACKS + (G.kb_track + 1 + r) % MTRACKS; }" in SRC,
      "v0.46 CHORD's keyboards default to the tracks after NOTE's (the owner: keyboard 1, keyboard 2 and the chords all went to the same place)")
check("draw_text(0, 46, buf, 1);                   /* v0.46" in SRC and "draw_text(50, 37, buf, 1);" not in code(SRC[SRC.index("} else if (mode == MODE_CHORD) {"):SRC.index("} else if (mode == MODE_MUTE) {")]),
      "v0.46 the CHORD screen's track / channel line is full width (a channel above 9 ran off the edge)")
check("static inline uint8_t *song_pat_a(void) { int c = G.song_cur % 8; return c ? G.songx_pat[c - 1] : G.song_pat; }" in SRC
      and "G.song_pat[" not in code(SRC).replace("G.song_pat[0]", "") and code(SRC).count("SONG_PAT[") >= 15
      and "G.song_cur = (uint8_t)(c - 8); song_sel = 0; touched_global();" in code(body("handle_events")),
      "v0.46 8 songs (the owner): the song editor's bottom pads 9-16 pick song 1-8; every song access goes through the current one (song 1 = the old arrays)")
# ---- v0.43: 4-note chords on melodic steps, in chord slots, from recording ----
_rs43 = code(body("record_step"))
check("if (iv != v.ch2 && iv != v.ch3 && iv != v.ch4) {" in _rs43
      and "if (!v.ch2) v.ch2 = (int8_t)iv; else if (!v.ch3) v.ch3 = (int8_t)iv; else if (!v.ch4) v.ch4 = (int8_t)iv;" in _rs43,
      "v0.43 recording: up to 4 notes land on one step (a 5th note is not added)")
check('static const struct { const char *name; int8_t a, b, c; } CHORDS[] = {' in SRC and '{"maj7", 4, 7, 11}, {"m7", 3, 7, 10}, {"7", 4, 7, 10}' in SRC
      and "CHORDS[i].a == a && CHORDS[i].b == b && CHORDS[i].c == c" in SRC and "sv.ch2 = CHORDS[ci].a; sv.ch3 = CHORDS[ci].b; sv.ch4 = CHORDS[ci].c;" in code(SRC)
      and code(SRC).count("chord_index(sv.ch2, sv.ch3, sv.ch4)") == 2,
      "v0.43 the step chord knob's sevenths are 4 notes (root, 3rd, 5th, 7th); the screen names / shows all 4")
check("uint8_t ch = (uint8_t)(tchan(t) - 1), notes[4];" in code(body("play_track")) and "nt[4];" in _ev4 and "static uint8_t slot_cap[4];" in SRC
      and "int8_t ch4;" in open(os.path.join(HERE, "steps.h"), encoding="utf-8").read() and "#define ST_MEL_SIZE 11u" in open(os.path.join(HERE, "steps.h"), encoding="utf-8").read()
      and "uint8_t s4[4] = {G.cslot[i][0], G.cslot[i][1], G.cslot[i][2], G.cslot4[i]};" in code(body("chord_pad_notes")),
      "v0.43 every note buffer holds 4 (the sequencer, CHORD pads, slot capture); melodic entries are 11 bytes (v0.49: + start, held); a slot's 4th note is read back")
# ---- v0.49: REC records what was played (a tester: "record a MIDI note so that it registers the entire time I hold it";
#      the owner 2026-12-07: recorded notes "as played", a GLOBAL quantize switch, drums too, no length knob) ----
_ps49, _rs49, _rf49, _rp49, _rh49 = (code(body(n)) for n in ("play_step", "record_step", "rec_finish", "rec_pend_add", "rec_held"))
_ps49 += code(body("play_track"))
_sh49 = open(os.path.join(HERE, "steps.h"), encoding="utf-8").read()
check("#define ST_DRUM_SIZE 5u" in _sh49 and "uint8_t off;" in _sh49 and "uint16_t held;" in _sh49
      and "e[M_OFF] = v->off; e[M_HELD] = (uint8_t)v->held; e[M_HELD + 1] = (uint8_t)(v->held >> 8);" in code(open(os.path.join(HERE, "steps.c"), encoding="utf-8").read())
      and "e[D_OFF] = v->off;" in code(open(os.path.join(HERE, "steps.c"), encoding="utf-8").read()),
      "v0.49 every step keeps its start (drums too), melodic steps how long they were held")
check("if (v.held && nr == 1 && !roll_c1[t]) gate = units_us(v.held, cur_step_us());" in _ps49
      and _ps49.find("gate = units_us(v.held") < _ps49.find("later_gate = gate;") < _ps49.find("int nn = play_step_notes("),
      "v0.49 a recorded note sounds as long as it was held (not with ratchets or a roll)")
check("uint32_t dly = v.off && !hold_of(v.cond) ? units_us(v.off, cur_step_us()) : 0;" in _ps49
      and "dly ? &OUT_LATER : &OUT, notes);" in _ps49 and "if (!dly) add_off(notes[i], ch, now + gate, (uint8_t)(t + 1));" in _ps49
      and "ratq[q].at_us = now + dly + (uint32_t)k * sub;" in _ps49
      and "ratq[q].at_us = later_at; ratq[q].gate_us = later_gate; ratq[q].tk1 = later_tk1; return;" in code(body("later_on")),
      "v0.49 a step recorded off the grid starts that late (its notes wait in ratq with their end), ratchets after it")
check("long_on" not in code(SRC) and "if (muted(t)) { if (held_notes[t].n) play_release(&held_notes[t], &OUT); continue; }" in _ps49,
      "v0.49b muting a track does not cut a long note: it plays to its end like any note (the owner 2026-12-07)")
check("uint32_t g = !S ? r : G.rec_loose ? loose_step(r, tr, S, W, now, &off) : nearest_sounding_step(r, tr, S, W, now);" in _rs49
      and "v.off = off; v.held = 0; v.cond &= 0x0F;" in _rs49 and "v.vel = vel; v.off = off;" in _rs49
      and "if (ok && key) rec_pend_add(key, t, P, s, note, now);" in _rs49 and _rs49.find("v.held = 0;") < _rs49.find("rec_pend_add("),
      "v0.49 REC: quantize on = the nearest step, off = the step it came after + how far (melodic and drums); a new note has no held time yet and no TIE / SLIDE")
check('    {"Quantize",    0, MK_ENUM,   2, &G.rec_loose, .names = NM_QUANT},' in SRC and SRC.index('{"Quantize",') < SRC.index('{"Autosave",') and 'NM_QUANT[2] = {"on", "off"};' in SRC
      and "uint8_t rec_loose;" in SRC and "reserved4" not in code(SRC),
      "v0.49 BROWSER > Quantize, the first row of the top page (one switch, saved; an older save = on)")
check("uint32_t u = held_units(now - recp[i].on_us, cur_step_us(), (uint32_t)tlen(P, t) * 128u);" in _rf49
      and "if (iv && iv != v.ch2 && iv != v.ch3 && iv != v.ch4) return;" in _rf49
      and "if (v.held >= u) return;" in _rf49 and "v.held = (uint16_t)u;" in _rf49 and "touched_pattern(P);" in _rf49,
      "v0.49 letting go writes how long it was held (at most one loop) if the step still plays that note; a chord keeps its longest")
check("rec_finish(old, now); f = old;" in _rp49 and "if (recp[i].key == key) rec_finish(i, now);" in code(body("rec_release")),
      "v0.49 a full table of held notes finishes its oldest (a lost note-off never stops later notes getting their length)")
check("if (rec_held(t, CURPAT, track_pos(t, gp), now)) continue;" in _ps49
      and "if (now - recp[i].on_us < 2u * (uint32_t)tlen(P, t) * cur_step_us()) h = true;" in _rh49 and "else rec_finish(i, now);" in _rh49,
      "v0.49 a step whose recorded note is still held doesn't play over it (two loops at most)")
check("rec_release((uint16_t)(pad + 1), us_now());" in code(body("live_release"))
      and code(SRC).count("0, now, (uint16_t)(pad + 1));") == 2 and "record_step(t, note, lv, vel, now, 0);" in code(body("record_hit")),
      "v0.49 NOTE + CHORD pads record with their pad as the key and their release sets the length; drum hits have none")
check("record_step(t, note, lv, vel, now, REC_KEY_MIDI(ch0, note));" in code(body("record_in"))
      and "#define REC_KEY_MIDI(c, n) ((uint16_t)(0x800u | (uint16_t)(c) << 7 | (n)))" in SRC
      and "if ((pkt[0] & 0xF) == 0x8 || ((pkt[0] & 0xF) == 0x9 && !pkt[3]))" in code(SRC)
      and "rec_release(REC_KEY_MIDI(pkt[1] & 0xF, pkt[2] & 0x7F), now);" in code(SRC),
      "v0.49 MIDI IN: a note-off (or note-on velocity 0) on FLAME seq sets the length of the note it ends (every channel its own key)")
check("for (int i = 0; i < NRECP; i++) if (recp[i].key) rec_finish(i, us_now());" in code(body("stop")),
      "v0.49 a note still held at STOP ends there")
_sk49 = code(body("step_knob"))
check("if (knob_page == 0 && k == 3 && fire_held(IN_SHIFT)) v *= 8;" in _ev
      and 0 <= _sk49.find("if (knob_page == 0)") < _sk49.find("step_nudge(&sv, v)") < _sk49.find("cond_of(sv.cond)") < _sk49.find("sv.held = 0;") and "sv.len" not in code(SRC) and "2D length" not in SRC
      and "sv.held = 0;" in _sk49 and _sk49.find("sv.held = 0;") > _sk49.find("pos += v;"),
      "1D nudges timing, 2D turns the gate; turning the gate on a recorded note puts it back on its gate")
# ---- v0.49 UNIVERSAL (GitHub issue 5): SELECT as a knob of the page, the page number big on GRID ----
check("} else if (mode == MODE_UNI && fire_held(UNI_EDIT_BTN)) {" in code(SRC) and "uni_ed = 2; uni_ed_idx = UNI_SEL_SLOT;" in code(SRC)
      and "if (uni_knob_get(G.uni_page, UNI_SEL_SLOT, &kn)) midi_sendn(m, uni_knob_turn(kn, &uni_kv[G.uni_page][UNI_SEL_SLOT], d, m));" in code(SRC),
      "v0.49 UNIVERSAL: ALT + turn SELECT edits the page's SELECT knob; SELECT alone sends it (relative CC for DAW lists)")
check('scr_popup(t, G.uni_page + 1, "of 8", G.uni_page, 0, UNI_PAGES - 1, unsaved());' in code(SRC) and 'if (uni_ed_idx == UNI_SEL_SLOT) cat(stat, "SELECT");' in code(SRC),
      "v0.49 UNIVERSAL: a page change shows 'Page <name>' and its number big; editing SELECT says SELECT")
_ma = code(body("mute_all"))
check("if (snap_kind == (on ? 1 : 2) && now == (on ? 0xFFFFFFFFu : 0u) && !sv) {" in _ma and "for (int t = 0; t < TRACKS; t++) mute_set(t, mute_snap >> t & 1);" in _ma
      and "solo_to(solo_snap);" in _ma and "mute_snap = now; solo_snap = sv; snap_kind = on ? 1 : 2;" in _ma
      and re.search(r"for \(int t = 0; t < TRACKS; t\+\+\) mute_set\(t, on\);\s*solo_to\(0\);", _ma) is not None and _ma.find("mute_snap = now;") > _ma.find("snap_kind = 0;"),
      "v0.43 clear / mute all: each also ends a solo; the same button again puts back the mutes AND the solo if nothing changed, else does its job again")
check("if (p == CURPAT) R = Gn = B = 7;" in code(body("paint_mute")) and "else pat_rgb(p, in_chain(p) ? 4 : 1, &R, &Gn, &B);" in code(body("paint_mute")),
      "v0.43 launcher: the playing pattern is white (the owner: its colour at full was too close to the others), chained middle, the rest dim")
check("} else if (mode == MODE_MUTE && fire_held(IN_ALT)) {" in _ev4 and "cg_cur = (cg_cur - 1 + (d > 0 ? 1 : 7)) % 8 + 1;" in _ev4
      and _ev4.find("} else if (mode == MODE_MUTE && fire_held(IN_ALT)) {") < _ev4.find("} else if (mode == MODE_NOTE && fire_held(IN_ALT)) {"),
      "v0.41 ALT + SELECT in MUTE = which choke group (1-8, wraps); the painted pads show it while ALT is held")
_pt = code(body("paint"))
_pe = _pt.find("if (dawm) {")
check("LED_GRID" not in code(body("paint_drums"))
      and 0 <= _pe < _pt.find("} else {", _pe) < _pt.find("led_set(LED_NOTE_Y, mode == MODE_NOTE")
      and _pt.find("} else {", _pe) < _pt.find("led_set(LED_PLAY_G, run ? 7 : 0);")
      and _pt.find("} else {", _pe) < _pt.find("} else if (mode == MODE_DRUM) {", _pe)
      and _pt.count("led_set(LED_NOTE_Y") == 2 and _pt.count("led_set(LED_PLAY_G") == 2,
      "v0.49b each button light is written ONCE per paint (TIM4 shows the in-between value: GRID < > flickered on DRUM pad hits, NOTE / DRUM while scrolling DAW faders); DAW mode's lights in the if (dawm) branch, the rest in its else, DRUM's GRID page lights there too")
check("case IN_PERFORM: if (down) { dawm_view ^= 1; dirty = true; } break;" in code(SRC),
      "v0.49b DAW mode: PERFORM flips the fader / button views (the owner: one button for both)")
_lp51 = code(body("main"))
check(0 <= _lp51.find("count_tick(now);") < _lp51.find("if (playing) {") and "if (count_n) paint_count();" in code(body("paint"))
      and code(body("paint")).find("if (count_n) paint_count();") < code(body("paint")).find("paint_dawm();"),
      "v0.51 the count-in runs every pass before the step boundaries, and its squares are painted over every view (its timing: nav_test.py)")
# ── v0.52: a whole pattern from a computer (host 17) ──
_pp, _pl, _hp = code(body("pat_piece")), code(body("pat_load")), case_text("HC_PAT")
check("if (!at) { undo_len[b] = 0; undo_open = false; }" in _pp and "if (undo_len[b] || at + n / 2 > UNDO_MAX) return false;" in _pp
      and _pp.find("UNDO_MAX) return false;") < _pp.find("undo_buf[b][at++] = "),
      "v0.52 a pattern's pieces go into the spare undo buffer, never past its end, and never into one an edit's snapshot took meanwhile")
check("if (undo_len[b] || len > UNDO_MAX) return false;" in _pl and "undo_cur = b; undo_pat = p;" in _pl
      and "if (undo_do()) return true;" in _pl and re.search(r"undo_pat = -1;\s+return false;", _pl) is not None,
      "v0.52 a received pattern loads through undo_do (so SHIFT + REC takes it back); a refused one leaves no undo point")
check("h.data ? pat_piece((unsigned)h.arg, h.data, h.len) : h.arg < 0 || pat_load(h.arg, h.len)" in _hp and "steps_mem[i]" in _hp,
      "v0.52 host 17: pieces, then load, answered with where the patterns are")
check("if (!tud_midi_mounted()) return; memcpy(m, H, sizeof H); m[n - 1] = 0xF7; tud_midi_stream_write(sx_cab, m, n);" in re.sub(r"\s+", " ", code(body("host_answer"))),
      "v0.52 the one sender of the host answers: header, F7, only while connected")

print(f"wiring_test: {p} passed, {f} failed (expected {EXPECTED})")
sys.exit(1 if f or p + f != EXPECTED else 0)

