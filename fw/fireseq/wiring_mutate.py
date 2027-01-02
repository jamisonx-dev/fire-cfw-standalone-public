"""Mutation check for wiring_test.py: undo each review fix in a temp copy; every one must turn the test red.
    python3 wiring_mutate.py ."""
import os, shutil, subprocess, sys, tempfile
src = sys.argv[1]
d = tempfile.mkdtemp()
for f in ("main.c", "fire_hw.c", "fire_hw.h", "usb_descriptors.c", "wiring_test.py", "Makefile", "compact.c", "uni.c", "steps.h", "steps.c"):   # (steps.h: v0.43 entry size check; steps.c: v0.49 entry fields)
    shutil.copy(os.path.join(src, f), d)
# the copy must pass untouched first: a test that cannot run (a file missing here) would make every mutation "red"
if subprocess.run([sys.executable, os.path.join(d, "wiring_test.py")], capture_output=True).returncode != 0:
    print("the unmutated copy fails: nothing measured"); sys.exit(1)
SHARD = sys.argv[2] if len(sys.argv) > 2 else '0/1'   # k/n: only every n-th mutation from the k-th (run the shards side by side)
M = [  # (file, old, new)
 ('fire_hw.c', '    if (evq_r == evq_w) return rin_event(&rin);', '    if (evq_r == evq_w) return -1;'),
 ('fire_hw.c', ' || rin_held(&rin, idx); }', '; }'),
 ('fire_hw.c', '    return v + rin_turn_take(&rin, RIN_SELECT);', '    return v;'),
 ('main.c', '    rin_tick(&rin, ms_ticks);                       /* v0.31r', '    /* v0.31r'),
 ('main.c', '        int res = rin_cmd(&rin, h.arg, h.data, h.len, ms_ticks);', '        int res = 0;'),
 ('main.c', '    for (int g = 0; g < 4; g++) G.grid_layout[g] = 0;', '    for (int g = 0; g < 4; g++) (void)g;'),
 ('main.c', '        midi_send3((uint8_t)(0xB0 | live[pad].chan), live[pad].note, live[pad].off);', '        midi_send3((uint8_t)(0x80 | live[pad].chan), live[pad].note, 0);'),
 ('main.c', 'static void touched_global(void) { global_dirty = true; touched_lazy(); }', 'static void touched_global(void) { global_dirty = true; }'),
 ('main.c', '    commit_pending();                               /* live-play', '    /* live-play'),
 ('main.c', 'save_due || save_lazy_due || save_run', 'save_due || save_run'),
 ('main.c', '            if (save_forced_run) save_force = true;     /* a SAVE NOW that failed', '            /* a SAVE NOW that failed'),
 ('main.c', 'if (converted) { save_due = ms_ticks + 3000; save_force = true; }', 'if (converted) { save_due = ms_ticks + 3000; }'),
 ('main.c', '    /* 03 / 04 / 05 (light speed', '    case HC_SPEED: break;\n    /* 03 / 04 / 05 (light speed'),
 ('main.c', '        crash_stage(ST_GATES);\n', '        crash_stage(ST_GATES);\n        if (!lt_on && !playing) lights_on(false);\n'),
 ('main.c', '    RTC->BKP14R = BUILD_ID;', '    /* (build id not stamped) */'),
 ('main.c', '    mpu_ram_xn();                                   /* RAM is never code', '    /* RAM is never code'),
 ('main.c', '    snap_take(f);\n', '\n'),
 ('main.c', 'static void __attribute__((noinline)) host_cmd(', 'static void host_cmd('),
 ('fire_hw.c', '    canary_watch_arm(out, out2, in, CHAIN);\n', ''),
 ('fire_hw.c', '    for (int i = 0; i < 3; i++)\n        if (w[i] == g)', '    for (int i = 0; i < 28; i++)\n        if (w[i] == g)'),
 ('fire_hw.c', '    encoder_step();\n    { uint32_t l = TIM4->CNT;', '    canary_watch_disarm();\n    encoder_step();\n    { uint32_t l = TIM4->CNT;'),
 ('fire_hw.c', 'DWT->FUNCTION0 = 6; return;', 'DWT->FUNCTION0 = 5; return;'),
 ('fire_hw.c', '    SLIP_CHECK(3);\n', '\n'),
 ('fire_hw.c', '        if (seen != want) t4_recheck(seen, want, exc, sp_read());', '        if (0) t4_recheck(seen, want, exc, sp_read());'),
 ('main.c', '    snap_take((const uint32_t *)(sp_now < sp0 ? sp_now : sp0));', '    /* no snapshot */'),
 ('main.c', '    NVIC_SetPriority(DebugMonitor_IRQn, 0);', '    NVIC_SetPriority(DebugMonitor_IRQn, 2);'),
 ('main.c', '            if (held_t >= 0 && held_row < 0) { knob_page ^= 1; ctl_hold_turned(&hold); }', '            knob_page ^= 1; if (0) {'),
 ('main.c', '{ knob_page ^= 1; ctl_hold_turned(&hold); }', '{ knob_page ^= 1; }'),
 ('main.c', '    if ((b & 3) == 0) return (k & 3) == 0 ? KB_SWING : 16 + (k & 3);', '    if ((b & 3) == 0) return 16 + (k & 3);'),
 ('main.c', '!G.mark_off && (G.mark_space == 1 ? s % 16 == 0 : s % 4 == 0)', '(s % 4 == 0)'),
 ('main.c', '{0, 0, 0, 0, 0, 0, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0, 0};', '{0, 0, 0, 0, 0, 0, 5, 5, 0, 5, 5, 5, 5, 5, 5, 5, 0, 0};'),
 ('main.c', '"Steps", "Hold step",', '"Steps", "Hold a step",'),
 ('main.c', 'int m = ctl_row_press(&held_row, &turned, &row_consumed, row);', 'int m = -1; held_row = row; turned = 0;'),
 ('main.c', '    row_consumed = 0;                               /* nor does a pending chord of row buttons */', '    /* (chord not forgotten) */'),
 ('main.c', '                else if (pst == 1) { R = rgb[0] ? 1 : 0; Gn = rgb[1] ? 1 : 0; B = rgb[2] ? 1 : 0; }', '                else { R = rgb[0] ? 1 : 0; Gn = rgb[1] ? 1 : 0; B = rgb[2] ? 1 : 0; }'),
 ('main.c', 'int R, Gn, B, pst = ctl_fader_pad(c, tl);', 'int R, Gn, B, pst = c < 8 ? 2 : 0;'),
 ('main.c', '            if (fire_held(IN_ALT)) { tap_tempo(); break; }   /* v0.24: ALT + STEP = tap tempo (a plain STEP is unchanged) */', '            /* (no tap tempo) */'),
 ('main.c', '    if (ext_clock) return;                          /* an external clock owns the tempo */', '    /* (external clock ignored) */'),
 ('main.c', 'int b = ctl_tap(&tap_state, ms_ticks);', 'int b = 120;'),
 ('main.c', 'm->kind == MK_INFO || m->kind == MK_ROOM || m->kind == MK_ABOUT) return;', 'm->kind == MK_INFO || m->kind == MK_ABOUT) return;'),
 ('main.c', 'for (const char *p = help_page(menu_grp); *p; p += strlen(p) + 1) n++;', ''),
 ('main.c', 'info_it.name = p; info_it.grp', 'info_it.grp'),
 ('main.c', 'int b = kb_base() + (idx == IN_GRID_R ? 12 : -12);', 'int b = kb_base() + (idx == IN_GRID_R ? 1 : -1) * (fire_held(IN_SHIFT) ? 1 : 12);'),
 ('main.c', 'slot_clr = -1; status_brief("slot cleared");', 'slot_clr = -1; cat(status_line, "slot cleared");'),
 ('main.c', 'm->kind == MK_INFO || m->kind == MK_ROOM || m->kind == MK_ABOUT) return;', 'm->kind == MK_INFO || m->kind == MK_ROOM) return;'),
 ('main.c', 'crash_about_value(m->n, &crash_boot, t4_note.magic', 'crash_about_value(m->n, 0, t4_note.magic'),
 ('main.c', '    {"About",       0, MK_SUB,    17, 0, {0}},', '    {"About",       0, MK_SUB,    16, 0, {0}},'),
 ('main.c', '    {"PC",       17, MK_ABOUT, ABOUT_PC, 0, {0}},      {"LR",       17, MK_ABOUT, ABOUT_LR, 0, {0}},\n    {"Crashes",  17, MK_ABOUT, ABOUT_TOTAL, 0, {0}},   {"Uptime",   17, MK_ABOUT, ABOUT_UPTIME, 0, {0}},', '    {"Crashes",  17, MK_ABOUT, ABOUT_TOTAL, 0, {0}},   {"Uptime",   17, MK_ABOUT, ABOUT_UPTIME, 0, {0}},\n    {"PC",       17, MK_ABOUT, ABOUT_PC, 0, {0}},      {"LR",       17, MK_ABOUT, ABOUT_LR, 0, {0}},'),
 ('main.c', 'uint32_t room = steps_room();', 'uint32_t room = ST_POOL;'),
 ('main.c', 'room / ST_MEL_SIZE', 'room / ST_DRUM_SIZE'),
 ('main.c', 'ratq[q].vel = tvel;', 'ratq[q].vel = LEVEL_VEL[lv];'),
 ('main.c', 'uint8_t tvel = (uint8_t)ctl_trk_vel(svel, trk_level(t));', 'uint8_t tvel = (uint8_t)svel;'),
 ('main.c', 'int svel = ctl_step_vel(LEVEL_VEL[lv], v.vel);', 'int svel = LEVEL_VEL[lv];'),
 ('main.c', '{ trkvol = !trkvol; hold_clear(); }', '{ trkvol = !trkvol; }'),
 ('main.c', 'if (down) trk_level_set(vtrack(view_top + pad / 16), ctl_trk_pad_level(pad % 16));', 'if (down) trk_level_set(vtrack(view_top + pad / 16), 127);'),
 ('main.c', 'const uint8_t pkt[4] = {0x0F, a, 0, 0};', 'const uint8_t pkt[4] = {0x05, a, 0, 0};'),
 ('main.c', '            if (down) up_wait &= ~((uint64_t)1 << pad);', '            if (down) { up_wait &= ~((uint64_t)1 << pad); break; }'),
 ('main.c', '    check_hold();\n    pads_up_due();', '    check_hold();'),
 ('main.c', '            if (pad_hold_ms()) { up_wait |= (uint64_t)1 << pad; up_ms[pad] = ms_ticks; }\n            else live_release(pad);', '            live_release(pad);'),
 ('main.c', 'ms_ticks - up_ms[pad] >= pad_hold_ms()', 'ms_ticks - up_ms[pad] >= 0'),
 ('main.c', '    if (!G.pad_hold_v28) { G.pad_hold = PAD_HOLD_DEFAULT; G.pad_hold_v28 = 1; }', '    if (!G.pad_hold_v28) { G.pad_hold_v28 = 1; }'),
 ('main.c', '    if (m != MODE_MUTE) mom_v = 0;                  /* v0.41', '    /* v0.41'),
 ('main.c', 'mode == MODE_DRUM && (fire_held(IN_ALT) || pick_on) && k < 2', 'mode == MODE_DRUM && (fire_held(IN_ALT) || pick_on) && k < 3'),
 ('main.c', 'int t = vtrack(view_top + r), len = tlen(CURPAT, t);', 'int t = view_top + r, len = tlen(CURPAT, t);'),
 ('main.c', '    if (is_cc(t)) {                             /* a CC track', '    if (0) {                             /* a CC track'),
 ('main.c', 'out_cc(ch, tnote(t), v.lock ? (uint8_t)(v.lock - 1) : (uint8_t)svel);', 'out_cc(ch, tnote(t), (uint8_t)svel);'),
 ('main.c', 'out_cc(ch, tnote(t), v.lock ? (uint8_t)(v.lock - 1) : (uint8_t)svel);', 'out_cc(ch, tnote(t), v.lock ? (uint8_t)(v.lock - 1) : LEVEL_VEL[lv]);'),
 ('main.c', 'if (!is_cc(i) && tnote(i) == note', 'if (tnote(i) == note'),
 ('main.c', '(uint8_t)(i == 2 ? 0x00 : 0xFF)', '(uint8_t)(i == 2 ? 0xFF : 0xFF)'),
 ('main.c', 'static void edited_pattern(int p) { undo_edited(p); ', 'static void edited_pattern(int p) { '),
 ('main.c', '    undo_begin(P, true);', '    undo_begin(P, false);'),
 ('main.c', '            undo_begin(CURPAT, false);', '            /* undo_begin(CURPAT, false); */'),
 ('main.c', '        undo_begin(to, false);', '        /* undo_begin(to, false); */'),
 ('main.c', 'if (undo_open && held_pad < 0 && held_row < 0 && !(undo_rec && rec_arm && (playing || ext_playing))) undo_open = false;', 'if (undo_open && held_pad < 0 && held_row < 0 && !(rec_arm && (playing || ext_playing))) undo_open = false;'),
 ('main.c', 'if (fire_held(IN_SHIFT)) { undo_do(); break; }', 'if (fire_held(IN_SHIFT) && 0) { undo_do(); break; }'),
 ('main.c', '    cancel_save_of(KIND_PAT(p));                    /* a save of p reads', '    /* a save of p reads'),
 ('main.c', 'if (undo_gok) { undo_cur ^= 1; undo_pat = p; }', 'if (1) { undo_cur ^= 1; undo_pat = p; }'),
 ('main.c', 'steps_read(CURPAT, t, track_pos(t, gp), &v)', 'steps_read(CURPAT, t, track_pos(t, g), &v)'),
 ('main.c', 'int nr = ctl_roll_hits(roll_c1[t] - 1);', 'int nr = 0;'),
 ('main.c', 'if (fire_knob_pending(k)) held_row_turned = true;', 'if (0) held_row_turned = true;'),
 ('main.c', 'head = track_pos(t, roll_g(t, last));', 'head = track_pos(t, last);'),
 ('main.c', 'if (roll_pads >> pad & 1) roll_release(pad); else live_release(pad);', 'live_release(pad);'),
 ('main.c', '        if (pad >= 0 && down && (roll_ready() || (roll_pads && roll_shown()))) { roll_press(pad); continue; }', '        if (pad >= 0 && down && roll_ready()) { roll_press(pad); continue; }'),
 ('main.c', 'if (c >= 0 && !roll_c1[t]) roll_at[t] = roll_anchor();', 'if (c >= 0) roll_at[t] = roll_anchor();'),
 ('main.c', 'return (playing && pending >= 0) ? (uint32_t)pending : gstep;', 'return gstep;'),
 ('main.c', 'has_played = false; memset(roll_at, 0, sizeof roll_at); }', 'has_played = false; }'),
 ('main.c', '            if (roll_key_used) {}\n', '            if (0) {}\n'),
 ('main.c', 'mode == MODE_DRUM || mode == MODE_MUTE ? KC_DRUM : KC_STEP;', 'mode == MODE_DRUM ? KC_DRUM : KC_STEP;'),
 ('main.c', 'c > KC_DRUM ? KC_DRUM : c;', 'c > KC_N - 1 ? KC_N - 1 : c;'),
 ('main.c', 'G.uni_bank : *kc_bank(kctx())) & 3;', 'G.uni_bank : G.knob_bank) & 3;'),
 ('main.c', 'menu_sel = 0; menu_kc = kctx(); dirty = true;', 'menu_sel = 0; dirty = true;'),
 ('main.c', '    kc_init_copies();', '    /* kc_init_copies(); */'),
 ('main.c', '        uint8_t ch = (uint8_t)(kb_chan(kc, b, k) - 1);', '        uint8_t ch = (uint8_t)(kb_chan(0, b, k) - 1);'),
 ('main.c', '                    vel = level16_vel(grid_padnum(r, c));', '                    vel = LIVE_VEL;'),
 ('main.c', 'grid_lvl(g) ? lv16_note :', 'grid_lvl(g) ? (uint8_t)(grid_base(g) + p) :'),
 ('main.c', '} else { last_g = g; last_note = note; }', '}'),
 ('main.c', '    int g = last_g, n = last_note;', '    int g = -1, n = 0;'),
 ('main.c', '            if (down) lv16_toggle();\n            continue;', '            if (down) lv16_toggle();'),
 ('main.c', 'return lv16_on && g == lv16_g;', 'return lv16_on;'),
 ('main.c', 'led_set(LED_ROW_G[0], lv16_on ? 7 : 1);', 'led_set(LED_ROW_G[0], 0);'),
 ('main.c', 'lv = vel < 80 ? LV_SOFT : vel < 114 ? LV_NORMAL : LV_ACCENT;', 'lv = LV_NORMAL;'),
 ('main.c', 'bool editing = fire_held(IN_ALT) || pick_on;', 'bool editing = fire_held(IN_ALT);'),
 ('main.c', '&& (!is_x(i) || !track_unused(i) || G.x_note[x_of(i)])) t = i;', ') t = i;'),
 ('main.c', ' || G.x_note[x_of(i)])) t = i;', ')) t = i;'),
 ('main.c', 'else { roll_key = true; roll_key_used = false;', 'else { roll_key = false; roll_key_used = false;'),
 ('main.c', 'PATTERNS, playing || ext_playing, CURPAT, &q);', 'PATTERNS, playing, CURPAT, &q);'),
 ('main.c', '        if (r == CQ_QUEUE) queued_pat = q;', '        if (r == CQ_QUEUE) CURPAT = (uint8_t)q;'),
 ('main.c', '(uint8_t)(r != CQ_REFUSE), (uint8_t)(CURPAT & 0x7F),', '1, (uint8_t)(CURPAT & 0x7F),'),
 ('main.c', 'static bool bar_msgs;', 'static bool bar_msgs = true;'),
 ('main.c', '        bar_msgs = h.arg == 1;', '        bar_msgs = true;'),
 ('main.c', '    if (bar_msgs && tud_midi_mounted()) {', '    if (tud_midi_mounted()) {'),
 ('main.c', 'ctl_bar_msg(bm, g, PAGE, CURPAT,', 'ctl_bar_msg(bm, g, PAGE, was_pat,'),
 ('main.c', '    FLASH->ACR = FLASH_ACR_LATENCY_3WS |', '    FLASH->ACR = FLASH_ACR_LATENCY_2WS |'),
 ('fire_hw.c', '    bool entry_ok = crash_t4_entry_ok(sp_in, t4_sp0);', '    bool entry_ok = true;'),
 ('fire_hw.c', '        t4_entry_note(sp_in, exc);\n', '        tim4_slip(1, sp_in, t4_sp0, t4_sp0);\n'),
 ('fire_hw.c', '        t4_in = t4_sp0;                             /* (a real slip', '        t4_in = sp_in;                              /* (a real slip'),
 ('fire_hw.c', '    if (entry_ok) {                                 /* (the return slot is found from the entry address) */', '    if (1) {'),
 ('fire_hw.c', '    t4_note.count++; t4_note.ms = ms_ticks; t4_note.kind = T4V_ENTRY;', '    t4_note.ms = ms_ticks; t4_note.kind = T4V_ENTRY;'),
 ('fire_hw.c', '        if (r > vdd_stat.hi) vdd_stat.hi = r;', '        if (r < vdd_stat.hi) vdd_stat.hi = r;'),
 ('fire_hw.c', '    ADC1->SMPR1 = 7u << 21;', '    ADC1->SMPR1 = 0;'),
 ('main.c', '            if (h.arg == 1) { loop_max_us = 0; fire_vdd_reset(); }', '            if (h.arg == 1) { loop_max_us = 0; }'),
 ('main.c', '#define HOST_VERSION 14', '#define HOST_VERSION 13'),
 ('fire_hw.c', '        if (dual) out2[i] = (uint8_t)~ledpat_byte(&led_fine[i * 8], lit);', '        if (dual) out2[i] = (uint8_t)~ledpat_byte(&led_level[i * 8], lit);'),
 ('fire_hw.c', '        if (dual) out2[i] = (uint8_t)~ledpat_byte(&led_fine[i * 8], lit);', '        out2[i] = (uint8_t)~ledpat_byte(&led_fine[i * 8], lit);'),
 ('fire_hw.c', '    if (dual) {                                     /* (one frame only', '    {                                               /* (one frame only'),
 ('fire_hw.c', '    uint8_t dual = led_dual;', '    uint8_t dual = 1;'),
 ('main.c', '    led_dual = 1;                                   /* v0.34b', '    /* v0.34b'),
 ('main.c', '    led_dual = 0;                                   /* v0.34b', '    /* v0.34b'),
 ('fire_hw.c', '            *(volatile uint8_t *)&SPI2->DR = out2[i];', '            *(volatile uint8_t *)&SPI2->DR = out[i];'),
 ('fire_hw.c', '        (void)*(volatile uint8_t *)&SPI2->DR; (void)SPI2->SR;   /* drop', '        in[0] = *(volatile uint8_t *)&SPI2->DR; (void)SPI2->SR;   /* drop'),
 ('fire_hw.c', '        (void)*(volatile uint8_t *)&SPI2->DR; (void)SPI2->SR;   /* drop', '        (void)*(volatile uint8_t *)&SPI2->DR;   /* drop'),
 ('fire_hw.c', '        while (!(SPI2->SR & SPI_SR_TXE)) {}         /* the last byte has left the buffer for the wire */\n', '\n'),
 ('fire_hw.c', '            *(volatile uint8_t *)&SPI2->DR = out2[i];\n', '            *(volatile uint8_t *)&SPI2->DR = out2[i];\n            while (!(SPI2->SR & SPI_SR_RXNE)) {}\n'),
 ('fire_hw.c', '        if (dual) out2[i] = (uint8_t)~ledpat_byte(&led_fine[i * 8], lit);', '        if (dual) out2[i] = (uint8_t)ledpat_byte(&led_fine[i * 8], lit);'),
 ('fire_hw.c', '        { uint32_t g = TIM4->CNT - c0; t4_gap_us = (uint8_t)(g > 255 ? 255 : g); }\n', '\n'),
 ('fire_hw.h', 'led_level[idx] = led_fine[idx] = ledpat_fine(level);', 'led_level[idx] = ledpat_fine(level);'),
 ('fire_hw.c', 'memset((void *)led_fine, 0, sizeof led_fine); }', '}'),
 ('main.c', '        if (h.arg) hm_set_weight(h.arg);\n', '\n'),
 ('main.c', '    if (t4_gap_us) { int w = (int)((t4_gap_us * 256u + 250u) / 500u); if (w != hm_weight()) hm_set_weight(w); }', '    (void)0;'),
 ('main.c', '    hm_init(fb, led_level, led_fine, LED_FRAMES);', '    hm_init(fb, led_level, led_level, LED_FRAMES);'),
 ('fire_hw.c', 'out[b] = (uint8_t)~ledpat_byte(&led_level[b * 8], lit);   /* the long slot', 'out[b] = (uint8_t)ledpat_byte(&led_level[b * 8], lit);   /* the long slot'),
 ('fire_hw.c', '    uint32_t lit = led_lit[frame < LED_FRAMES ? frame : 0];', '    uint32_t lit = led_lit[frame];'),
 ('fire_hw.c', '    frame = (uint8_t)((frame + 1) % LED_FRAMES);', '    frame = (uint8_t)((frame + 1) % 7);'),
 ('fire_hw.c', '    TIM4->ARR = 499;', '    TIM4->ARR = 249;'),
 ('fire_hw.c', '    for (int f = 0; f < LED_FRAMES; f++) led_lit[f] = ledpat_lit(f, LED_FRAMES);   /* before the interrupt runs */\n', '\n'),
 ('fire_hw.h', 'led_level[idx] = led_fine[idx] = ledpat_fine(level);', 'led_level[idx] = led_fine[idx] = (uint8_t)level;'),
 ('main.c', '        if (dirty && !hostm && !flm) paint();', '        if (dirty && !flm) paint();'),
 ('main.c', '        if (hostm || flm) { if (hostm_flush && oled_flush()) hostm_flush = false; }', '        if (0) { }'),
 ('main.c', '    if (flm && (hm_byte(b) & HM_OLED_DONE)) hostm_flush = true;', '    if ((hm_byte(b) & HM_OLED_DONE)) hostm_flush = true;'),
 ('main.c', '            if (hm_exit(e, fire_held(IN_SHIFT))   ', '            if (0   '),
 ('main.c', '    if (d) out(0xB0, HM_FL_SELECT_CC, hm_rel(d));', '    if (d) out(0xB0, HM_FL_KNOB_CC, hm_rel(d));'),
 ('main.c', '    if (!flm && hostm_kept && hm_quiet(ms_ticks, hostm_seen)) { hostm_leave("host gone"); return; }', '    (void)0;'),
 ('main.c', 'if (hostm) { hostm_seen = ms_ticks; hostm_kept = true; }', 'if (hostm) { hostm_kept = true; }'),
 ('main.c', '        if (h.arg == 0 && hostm) { hostm_leave("host off"); break; }', '        (void)0;'),
 ('main.c', '    hostm = true; hostm_seen = ms_ticks;', '    hostm = true;'),
 ('main.c', '    for (int i = 0; i < IN_COUNT; i++) if (fire_held(i)) hostm_eat[i >> 3] |= (uint8_t)(1u << (i & 7));\n', '\n'),
 ('main.c', '                if (!(e & 0x80)) continue;          /* its release', '                /* its release'),
 ('main.c', '    led_dual = 0;                                   /* v0.34b: one LED slot again (the sequencer lights both alike) */\n    leds_clear();\n', '    led_dual = 0;\n'),
 ('main.c', '        led_set(LED_USER1, kb == 2 ? 5 : 0); led_set(LED_USER2, kb == 3 ? 5 : 0);', '        led_set(LED_USER1, kb == 2 ? 5 : 1); led_set(LED_USER2, kb == 3 ? 5 : 1);'),
 ('main.c', '        led_set(LED_CHANNEL, knob_page == 0 ? 5 : 0);', '        led_set(LED_CHANNEL, knob_page == 0 ? 5 : 1);'),
 ('main.c', 'mode == MODE_STEP && audition_on ? 4 : 1);', 'mode == MODE_STEP && audition_on ? 4 : 0);'),
 ('main.c', '    dirty = true;                                   /* paint() + render() draw the sequencer again */', '    /* paint() + render() draw the sequencer again */'),
 ('main.c', '    {"Host mode",   0, MK_ACT,    0, 0, .act = menu_host_now},', '    {"Host mode",   0, MK_ACT,    0, 0, .act = menu_surface_now},'),
 ('main.c', 'uni_note_next(mode, perf_last, MODE_MUTE, MODE_FADER)', 'uni_note_next(mode, perf_last, MODE_MUTE, MODE_UNI)'),
 ('main.c', '#define UNI_LAYER_BTN IN_SHIFT', '#define UNI_LAYER_BTN IN_ALT'),
 ('main.c', 'live[pad].cc = rel == UREL_CC; live[pad].off = p.off; live[pad].on = true;', 'live[pad].cc = rel == UREL_CC; live[pad].off = 0; live[pad].on = true;'),
 ('main.c', '                uni_copy_src = pad;                 /* (and it plays below, so you hear what it does) */\n            }', '                uni_copy_src = pad;\n                dirty = true; continue;\n            }'),
 ('main.c', 'if (src >= 0 && src != pad && fire_held(pad_of_input(src))) {', 'if (src >= 0 && src != pad) {'),
 ('main.c', '    if (any) save_soon();\n    uni_ed = 0;', '    uni_ed = 0;'),
 ('main.c', '                else if (e) uni_set(pg, key, ne, true);   /* type "off" = the pad is cleared */', ''),
 ('main.c', 'if (uni_ed != 2) { uni_ed = 2; uni_ed_idx = (G.uni_bank & 3) * 4 + k; dirty = true; continue; }', 'if (uni_ed != 2) { uni_ed = 2; uni_ed_idx = (G.uni_bank & 3) * 4 + k; dirty = true; }'),
 ('main.c', '        if (row >= 0 && mode == MODE_UNI) { uni_button(row, down); continue; }', ''),   # (v0.49: rows reach the mute-mode handler)
 ('main.c', 'G.uni_page = (uint8_t)np; touched_global(); pop_kind = 3;', 'G.uni_page = (uint8_t)np; edited_global(); pop_kind = 3;'),
 ('main.c', '            else if (mode == MODE_UNI && uni_ed == 1) uni_ed_kpage ^= 1;', '            else if (0) {}'),
 ('main.c', '    if (m != MODE_UNI) { if (uni_ed || uni_copy_src >= 0 || uni_unsaved()) uni_edit_end(); uni_held = 0; uni_latch_off(-1); }', '    if (m != MODE_UNI) { if (uni_ed || uni_copy_src >= 0 || uni_unsaved()) uni_edit_end(); uni_held = 0; }'),
 ('main.c', '    if (uw.state) return;                           /* v0.31', '    /* v0.31'),
 ('main.c', '            if (others + ulen <= UNI_BUDGET) { kind = KIND_UNI(p); break; }', '            kind = KIND_UNI(p); break;'),
 ('main.c', 'uni_slots_state(saving_kind - KIND_UNI(0), US_SAVE, US_FREE);', 'uni_slots_state(saving_kind - KIND_UNI(0), US_SAVE, US_PEND);'),
 ('main.c', '            else if (IS_KIND_PAT(saving_kind)) pat_dirty |=', '            else if (saving_kind >= KIND_PAT(0)) pat_dirty |='),
 ('main.c', '    if (r == CP_REFUSED) return false;              /* nothing was touched */\n', ''),
 ('main.c', '&undo_buf[0][0], sizeof undo_buf, sizeof batch, batch, &paint_saved', '&undo_buf[0][0], sizeof undo_buf, 0, batch, &paint_saved'),
 ('main.c', '    if (s >= 0 && uni_ps[s].state == US_SAVE) uni_save_cancel(page);', ''),
 ('main.c', '    if (!del && uni_size(page) + uni_used_others(page) > UNI_BUDGET) {', '    if (0) {'),
 ('main.c', 'r = !pl ? UR_FAIL : uni_sum(pl, uw.len) != sum ? UR_SUM : uni_check(pl, uw.len);', 'r = !pl ? UR_FAIL : uni_sum(pl, uw.len) != sum ? UR_SUM : UR_OK;'),
 ('main.c', '8u + (have == uw.len ? (have + 3u) / 4u : have / 4u)', '8u + (uw.len + 3u) / 4u'),
 ('main.c', '    if (uw.state == 1 && ms_ticks - uw.last_ms > 3000) { store2_cancel(); uw.state = 0; uni_touch(uw.page); return; }', ''),
 ('main.c', '            uni_values_reset(p);\n        }', '        }'),
 ('main.c', '    G.uni_page %= UNI_PAGES; G.uni_bank &= 3;', ''),
 ('main.c', ' || uni_unsaved() ||', ' ||'),
 ('main.c', '                if (kn.type != UK_NONE) uni_set(pg, key, ne, false);\n                else if (e) uni_set(pg, key, ne, true);', '                if (kn.type != UK_NONE) uni_set(pg, key, ne, false);'),
 ('main.c', 'static void uni_save_reader(const void *ctx, uint32_t off, uint8_t *dst, uint32_t n) { (void)ctx; uni_cur_read(&uni_wcur, off, dst, n); }', 'static void uni_save_reader(const void *ctx, uint32_t off, uint8_t *dst, uint32_t n) { uint32_t bl; const uint8_t *b = uni_base(*(const int *)ctx, &bl); uni_patched_read(b, bl, uni_ps, UNI_SLOTS, *(const int *)ctx, 1u << US_SAVE, off, dst, n); }'),
 ('main.c', '        uni_cur_init(&uni_wcur, b, bl, uni_ps, UNI_SLOTS, p, 1u << US_SAVE);\n', '\n'),
 ('main.c', '    if (uni_cache[page].ok && uni_cache[page].ver == uni_pver[page]) return;', '    (void)0;'),
 ('main.c', '    uni_cached(page);\n    uint32_t s = uni_cache[page].stored;', '    uint32_t s = uni_cache[page].stored;'),
 ('main.c', 'static void uni_touch(int page) { uni_pver[page]++; dirty = true; }', 'static void uni_touch(int page) { (void)page; dirty = true; }'),
 ('main.c', '    uni_touch(page);\n    if (!del && uni_size(page)', '    if (!del && uni_size(page)'),
 ('main.c', '                uni_cached(p);                      /* (length + sum cached per page change: no walk here) */\n                uint32_t len = uni_cache[p].len, sum = uni_cache[p].sum;', '                uint32_t len = uni_patched_len(b, bl, uni_ps, UNI_SLOTS, p, UNI_ALL), sum = uni_patched_sum(b, bl, uni_ps, UNI_SLOTS, p, UNI_ALL);'),
 ('main.c', '    return uni_ix[key] == 255 ? 0 : r + UNI_HDR + UNI_ENT * (uint32_t)uni_ix[key];', '    int fi = uni_find(r, len, key);\n    return fi < 0 ? 0 : r + UNI_HDR + UNI_ENT * (uint32_t)fi;'),
 ('main.c', '                int nl = uni_latch_press(uni_lat, uni_pad_key(pad, ly), p, m);', '                int nl = 3; m[0] = (uint8_t)(0x90 | p.ch); m[1] = p.num; m[2] = p.on;'),
 ('main.c', '    if (page == G.uni_page && (key < 2 * UNI_PADS || key >= 2 * UNI_BTN_VPAD)) uni_latch_off(key >> 1);', ''),
 ('main.c', '            if (G.uni_page == p) uni_latch_off(-1);\n', '\n'),
 ('main.c', 'uni_edit_end(); uni_latch_off(-1); G.uni_page = (uint8_t)np;', 'uni_edit_end(); G.uni_page = (uint8_t)np;'),
 ('main.c', '    uni_latch_init(uni_lat);\n', '\n'),
 ('main.c', 'p.type == UT_LATCH && uni_latch_on(uni_lat, uni_pad_key(pad, ly))', 'p.type == UT_LATCH && (uni_tog[pg][ly] >> pad & 1)'),
 ('main.c', '    if (uni_host_busy()) { uni_ack(0x10, UR_BUSY, page); return; }\n    if (uw.state == 1) { store2_cancel(); uw.state = 0; }   /* a new begin restarts: the old write never counts */\n    uw.done = 0; uw.clen = 0; uw.gen = false;', '    if (uw.state == 1) { store2_cancel(); uw.state = 0; }   /* a new begin restarts: the old write never counts */\n    uw.done = 0; uw.clen = 0; uw.gen = false;\n    if (uni_host_busy()) { uni_ack(0x10, UR_BUSY, page); return; }'),
 ('main.c', '    if (uni_host_busy()) { uni_ack(0x15, UR_BUSY, page); return; }\n    if (uw.state == 1) { store2_cancel(); uw.state = 0; }\n    uw.done = 0; uw.clen = 0; uw.gen = true;', '    if (uw.state == 1) { store2_cancel(); uw.state = 0; }\n    uw.done = 0; uw.clen = 0; uw.gen = true;\n    if (uni_host_busy()) { uni_ack(0x15, UR_BUSY, page); return; }'),
 ('main.c', 'static bool uni_host_busy(void) { return uw.state == 2 || (uw.state == 0 && store2_busy()); }', 'static bool uni_host_busy(void) { return uw.state == 2; }'),
 ('main.c', '    if (uw.state && uw.page == page && uw.len > s) s = uw.len;\n', '\n'),
 ('main.c', '            if (udrop < 0) udrop = p;\n', '\n'),
 ('main.c', '            uni_drop_edits(p, "edits replaced");\n', '            for (int i = 0; i < UNI_SLOTS; i++) if (uni_ps[i].page == p) uni_ps[i].state = US_FREE;\n'),
 ('main.c', '        loop_last_us = now;\n', '\n'),
 ('main.c', '            if (h.arg == 1) { loop_max_us = 0; fire_vdd_reset(); }', '            if (h.arg == 1) { fire_vdd_reset(); }'),
 ('main.c', '        if ((pkt[0] & 0xF) == 0xB) fader_follow(pkt[1], pkt[2], pkt[3]);', '        (void)0;'),
 ('main.c', '    if (m && mode == MODE_FADER && (m >> fad_top & ((1u << VIEW_ROWS) - 1u))) dirty = true;', '    if (m) dirty = true;'),
 ('main.c', '    if (m && mode == MODE_FADER && (m >> fad_top & ((1u << VIEW_ROWS) - 1u))) dirty = true;', '    if (m && mode == MODE_FADER && (m >> fad_top & ((1u << VIEW_ROWS) - 1u))) dirty = true;\n    for (int f = 0; f < G.fad_n; f++) if (m >> f & 1) fader_send(f);'),
 ('main.c', '    if (m && mode == MODE_FADER && (m >> fad_top & ((1u << VIEW_ROWS) - 1u))) dirty = true;', '    if (m && mode == MODE_FADER && (m >> fad_top & ((1u << VIEW_ROWS) - 1u))) dirty = true;\n    if (m) touched_global();'),
 ('main.c', '    if (mode == MODE_DAW) { s.val = daw.val; s.n = daw.n; s.top = &daw_top; s.daw = true; }', '    if (mode == MODE_DAW) { s.val = daw.val; s.n = daw.n; s.top = &daw_top; }'),
 ('main.c', 'const uint8_t *rgb = s.daw ? daw.rgb[f] : FAD_RGB[G.fad_col[f] & 15];', 'const uint8_t *rgb = FAD_RGB[G.fad_col[f] & 15];'),
 ('main.c', '        bool add = !s.daw && f == s.n;', '        bool add = f == s.n;'),
 ('main.c', '    fader_send(f); touched_global();', '    fader_send(f);'),
 ('main.c', '    if (s.daw) { daw_set_fine(f, ctl_daw_tap_fine(v)); return; }', '    if (s.daw) { fader_send(f); return; }'),
 ('main.c', '    daw_set_fine(row, daw.fine[row] + v * step);', '    daw_set_fine(row, daw.fine[row] + v);'),
 ('main.c', '            } else if (fad_top + k < G.fad_n) fader_set(', '            } else if (0) fader_set('),
 ('main.c', 'static void daw_dirty(int row) { if (mode == MODE_DAW && row >= daw_top && row < daw_top + VIEW_ROWS) dirty = true; }', 'static void daw_dirty(int row) { (void)row; dirty = true; }'),
 ('main.c', 'uni_note_next(mode, note_last, MODE_NOTE, MODE_CHORD)', 'uni_note_next(mode, note_last, MODE_NOTE, MODE_UNI)'),
 ('main.c', 'uni_note_next(mode, drum_last, MODE_DRUM, MODE_UNI)', 'MODE_DRUM'),
 ('main.c', 'static void menu_dawm_now(void);\n', 'static void menu_dawm_now(void);\nstatic void menu_daw_now(void) {}\n'),
 ('main.c', '    else if (fader_mode()) paint_faders();', '    else if (mode == MODE_FADER) paint_faders();'),
 ('main.c', '        } else if (mode == MODE_FADER) {\n            scroll_faders(d);', '        } else if (0) {\n            scroll_faders(d);'),
 ('main.c', 'if (tap == 1) { steps_set(CURPAT, rt, rs, 0, 0); edited_pattern(CURPAT); }', ''),
 ('main.c', 'int hi = ctl_hold_add(&hold, pad, t, s, was_lit);', 'int hi = (ctl_hold_clear(&hold), ctl_hold_add(&hold, pad, t, s, was_lit));'),
 ('main.c', '    if (held_row >= 0 && ctl_held_long(held_row_ms, ms_ticks)) held_row_turned = true;\n', '\n'),   # v0.49a long row hold = tap again
 ('main.c', '    ctl_hold_age(&hold, ms_ticks);\n', '\n'),   # v0.49a long step hold = erase again
 ('main.c', 'held_row_turned = turned; held_row_ms = ms_ticks;', 'held_row_turned = turned;'),
 ('main.c', '                    hold.e[hi].at = ms_ticks;', '                    ;'),
 ('main.c', 'step_knob(hold.e[i].t, hold.e[i].s, k, v, i == hold.n - 1)', 'step_knob(held_t, held_s, k, v, true)'),
 ('main.c', '            if (got) ctl_hold_turned(&hold);', '            if (0) ctl_hold_turned(&hold);'),
 ('main.c', '            step_vel_turn(d * (fire_held(IN_ALT) ? 10 : 1));', '            step_vel_turn(d);'),
 ('main.c', '        } else if (mode == MODE_STEP && hold.n && held_row < 0 && !picker_on()) {', '        } else if (0) {'),
 ('main.c', 'if (i == hold.n - 1 && old != sv.vel)', 'if (old != sv.vel)'),
 ('main.c', '        sv.vel = (uint8_t)ctl_vel_turn(old, d);', '        sv.vel = (uint8_t)ctl_vel_turn(sv.vel, d);'),
 ('main.c', '    ctl_hold_turned(&hold);                         /* letting go must not erase them */', ''),
 ('main.c', ' || fire_knob_pending(3) || fire_encoder_pending()))', ' || fire_knob_pending(3)))'),
 ('main.c', ' : LV_ACCENT)); sv.vel = 0;', ' : LV_ACCENT));'),
 ('main.c', 'int k = sv.vel ? ctl_vel_bright(sv.vel) : LEVEL_BRIGHT[lv];', 'int k = LEVEL_BRIGHT[lv];'),
 ('main.c', '(uint8_t)level_shown(CURPAT, t, st)', '(uint8_t)level(CURPAT, t, st)'),
 ('main.c', ' v.ch2 = v.ch3 = v.ch4 = 0; v.vel = vel;', ' v.ch2 = v.ch3 = v.ch4 = 0;'),
 ('main.c', 'v.b = (uint8_t)((old & ~3) | lv); v.vel = vel;', 'v.b = (uint8_t)((old & ~3) | lv);'),
 ('main.c', 'record_hit(note, (uint8_t)(ch + 1), lv, grid_lvl(g) ? vel : 0, now);', 'record_hit(note, (uint8_t)(ch + 1), lv, 0, now);'),
 ('main.c', 'if (ctl_set_ok((unsigned)h.arg + i / 2)) ((uint8_t', 'if ((unsigned)h.arg + i / 2 < sizeof G) ((uint8_t'),
 ('main.c', 'if (h.len) { g_fix(); edited_global();', 'if (h.len) { edited_global();'),
 ('main.c', '        if (pkt[0] >> 4) { daw_in_packet(pkt); continue; }\n', '\n'),
 ('main.c', '        tud_midi_packet_write(pkt);\n        return;\n    }\n    for (int i = 0; i < n; i += 3) {', '        tud_midi_stream_write(DAW_CABLE, m, (uint32_t)n);\n        return;\n    }\n    for (int i = 0; i < n; i += 3) {'),
 ('main.c', '(end ? 4 + k : 4)', '(end ? 5 + k : 4)'),
 ('usb_descriptors.c', 'TUD_MIDI_JACKID_OUT_EMB(2), TUD_MIDI_JACKID_OUT_EMB(3),', 'TUD_MIDI_JACKID_OUT_EMB(2),'),
 ('main.c', 'live[q].on && !live[q].cc && live[q].chan', 'live[q].on && live[q].chan'),
 ('main.c', ' || live[q].n2 == ns[i] + 1', ''),
 ('main.c', '        if (ns[i] < 0) continue;\n', '\n'),
 ('main.c', '    if (!dawm) return;                              /* the rows (shared', '    /* the rows (shared'),
 ('main.c', '    if (ev->type == DE_LEVEL && ev->idx < DAW_STRIPS) dawm_lvl[ev->idx] = ev->val;\n', ''),
 ('main.c', 'no daw_init here: what the DAW already said stays */\n    dawm_names();\n', 'no daw_init here: what the DAW already said stays */\n'),
 ('main.c', '    daw_init(G.daw_proto % 3);                      /* v0.36b', '    /* v0.36b'),
 ('main.c', '    daw_fader(f, daw.fine[f], ms_ticks); ', '    '),
 ('main.c', '    if (s.daw && edge) daw_channel(edge);', '    if (s.daw && edge) daw_channel(1);'),
 ('main.c', '        if (hm_exit(e, fire_held(IN_SHIFT)) || e', '        if (e'),
 ('main.c', '    daw_release_all();                              /* every touched fader let go */\n', ''),
 ('main.c', '    if (dawm || hostm || paintm) return;', '    if (dawm || paintm) return;'),
 ('main.c', '        case IN_STOP:   dawm_press(idx, DB_STOP); break;', '        case IN_STOP:   if (0) dawm_press(idx, DB_STOP); break;'),
 ('main.c', '    status_brief("DAW off");', '    cat(status_line, "DAW off");'),
 ('main.c', '    status_brief("paint off");', '    cat(status_line, "paint off");'),
 ('main.c', '        status_brief_tick();                        /* v0.37d', '        /* v0.37d'),
 ('main.c', '    if (brief_msg && str_eq(status_line, brief_msg)) { status_line[0] = 0;', '    if (brief_msg) { status_line[0] = 0;'),
 ('main.c', '(int32_t)(ms_ticks - brief_until) < 0) return;', '(int32_t)(ms_ticks - brief_until) < 9999) return;'),
 ('main.c', 'if (flm || hostm) akai_events(); else if (dawm) dawm_events(); else if (paintm)', 'if (flm || hostm) akai_events(); else if (paintm)'),
 ('main.c', 'if (flm || hostm) akai_events(); else if (dawm) dawm_events(); else if (paintm) paintm_events(); else handle_events(now);', 'if (flm || hostm) akai_events(); else if (dawm) dawm_events(); else handle_events(now);'),
 ('main.c', '    if (paintm && !pm_view) { pm_paint(); return; } ', '    if (paintm && !pm_view) { pm_paint(); } '),
 ('main.c', '    if (paintm) { pm_screen(); return; }', '    if (paintm) { pm_screen(); }'),
 ('main.c', '        if (hm_exit(e, fire_held(IN_SHIFT))) { paintm_leave(); return; }', ''),
 ('main.c', '            if (!down) continue;\n            if (fire_held(IN_SHIFT)) paint_cur', '            if (fire_held(IN_SHIFT)) paint_cur'),
 ('main.c', '            if (fire_held(IN_SHIFT)) paint_cur = (uint8_t)paint_swatch(pad);   /* the palette: pick */\n            else if (pm_view) pm_color(pad);\n            else paint_tap', '            paint_tap'),
 ('main.c', '            if (a == PB_LOAD) pm_load(s); else if (a == PB_SAVE) pm_save(s);', '            if (a == PB_LOAD) pm_load(s);'),
 ('main.c', '    if (paint_btn_tick(&paint_b, ms_ticks, &s) == PB_SAVE) pm_save(s);', '    (void)paint_btn_tick;'),
 ('main.c', 'if (idx == IN_STOP && down && fire_held(IN_SHIFT) && !pm_view) {', 'if (idx == IN_STOP && down && !pm_view) {'),
 ('main.c', '    if (saving_kind == KIND_PAINT(s) && store2_busy_kind() == KIND_PAINT(s)) { store2_cancel(); saving_kind = -1; }   /* its bytes change now */\n    memcpy(paint_saved[s], paint_cv, PAINT_LEN);\n', '    memcpy(paint_saved[s], paint_cv, PAINT_LEN);\n    if (saving_kind == KIND_PAINT(s) && store2_busy_kind() == KIND_PAINT(s)) { store2_cancel(); saving_kind = -1; }   /* its bytes change now */\n'),
 ('main.c', '    if (!save_run) { saver_start(); save_paint_only', '    if (!save_run) { (void)0; save_paint_only'),
 ('main.c', '        else if (IS_KIND_PAINT(kind)) paint_pend &= (uint8_t)~(1u << p);\n', '\n'),
 ('main.c', '            else if (IS_KIND_PAINT(saving_kind)) paint_pend |= (uint8_t)(1u << (saving_kind - KIND_PAINT(0)));\n', '\n'),
 ('main.c', '        for (p = 0; p < PAINT_SLOTS; p++) if (paint_pend >> p & 1) { kind = KIND_PAINT(p); break; }', '        (void)0;'),
 ('main.c', 'batch, &paint_saved[0][0], paint_has,', 'batch, 0, 0,'),
 ('compact.c', '        if (c->paint_has >> s & 1) ok = store2_append(', '        if (c->paint_has >> s & 2) ok = store2_append('),
 ('main.c', 'if (r && (len == PAINT_LEN || len == PAINT_LEN_V37)) {', 'if (r) {'),
 ('main.c', '    if (paintm || hostm || dawm) return;', '    if (paintm) return;'),
 ('main.c', '    if (paintm || dawm) { hostm_say(); return; }', '    if (dawm) { hostm_say(); return; }'),
 ('main.c', '    if (dawm || hostm || paintm) return;', '    if (dawm || hostm) return;'),
 ('main.c', '    if (paintm || dawm) { hostm_say(); return; }', '    if (paintm) { hostm_say(); return; }'),
 ('main.c', '        if (daw_proto() != dawm_proto_seen) dawm_relock();', '        (void)dawm_relock;'),
 ('main.c', '            dawm_release(idx);\n', '\n'),
 ('main.c', '    for (int i = 0; i < IN_COUNT; i++) dawm_release(i);   /* v0.38b', '    /* v0.38b'),
 ('main.c', '    if (save_paint_only) p = PATTERNS;', '    if (0) p = PATTERNS;'),
 ('main.c', '    if (m->v == &G.daw_proto && *m->v != was) {', '    if (m->v == &G.daw_proto) {'),
 ('main.c', 'if (!have || memcmp(&f, &now, sizeof now)) {', 'if (!have) {'),
 ('main.c', '} else if (have && f.w[0] == 1) memcpy(&crash_boot.valid, f.w, sizeof f.w);', '}'),
 ('main.c', '    if (kind < 0 && crash_pend) kind = KIND_CRASH;', '    if (0) kind = KIND_CRASH;'),
 ('main.c', '            else if (saving_kind == KIND_CRASH) crash_pend = true;   /* v0.39 */\n', '\n'),
 ('main.c', '                memset(crash_rec.w, 0, sizeof crash_rec.w); crash_rec.magic = CRASH_REC_MAGIC; crash_pend = true;', '                crash_pend = true;'),
 ('main.c', 'crash_rec.w[0] ? (const void *)&crash_rec : 0}', '(const void *)&crash_rec}'),
 ('main.c', 'if ((paint_pend || crash_pend) && !save_run)', 'if (paint_pend && !save_run)'),
 ('main.c', '        if ((pkt[0] & 0xF) == 0x9) record_in(pkt[1] & 0xF, pkt[2], pkt[3], now);', '        (void)record_in;'),
 ('main.c', '    if (!rec_arm || !vel || note > 127 || ch0 > 15) return;', '    if (!vel || note > 127 || ch0 > 15) return;'),
 ('main.c', '    if (t < 0 && tchan(kb_track()) == c) t = kb_track();\n', '\n'),
 ('main.c', '    record_hit(note, c, lv, vel, now);\n    dirty = true;', '    dirty = true;'),
 ('main.c', '    int t = drum_track_for(note, chan1);', '    int t = -1;'),
 ('main.c', 'saving_kind == S2_KIND_GLOBAL) { G_saved_sum = g_sum(&G_snap); saves_global', 'saving_kind == S2_KIND_GLOBAL) { saves_global'),
 ('main.c', '    if (global_dirty && g_sum(&G) == G_saved_sum) global_dirty = false;', '    if (global_dirty && 0) global_dirty = false;'),
 ('main.c', '    for (uint32_t i = 0; i < sizeof *g; i++) { h ^= b[i]; h *= 16777619u; }', '    for (uint32_t i = 0; i < 8; i++) { h ^= b[i]; h *= 16777619u; }'),
 ('main.c', 'static struct { uint32_t at_us; uint8_t note, chan; bool live; uint8_t tk1; } offs[NOFFS];', 'static struct { uint8_t note, chan; uint32_t at_us; bool live; uint8_t tk1; } offs[NOFFS];'),
 ('main.c', '    if (brief_msg && str_eq(status_line, brief_msg))', '    if (brief_msg && !strcmp(status_line, brief_msg))'),
 ('main.c', '        bool other = fire_held(IN_BROWSER);', '        bool other = fire_held(IN_SHIFT);'),
 ('main.c', '        usb_ident = (uint8_t)(start_as_boot ^ (other ? 1u : 0u));', '        usb_ident = start_as_boot;'),
 ('main.c', '    load_state();\n    bank_view_apply();', '    bank_view_apply();'),
 ('main.c', '        if (flm || hostm) akai_events();', '        if (hostm) akai_events();'),
 ('main.c', '        if (dirty && !hostm && !flm) paint();', '        if (dirty && !hostm) paint();'),
 ('main.c', 'uint8_t cin = pkt[0] & 0xF;\n            if (cin == 0xB) hm_cc(pkt[2], pkt[3]);', 'uint8_t cin = pkt[0] & 0xF;\n            if (0) hm_cc(pkt[2], pkt[3]);'),   # FL Studio mode's lights
 ('main.c', 'if (!hostm) continue;\n            hostm_look();\n            if (cin == 0xB) hm_cc(pkt[2], pkt[3]);', 'if (!hostm) continue;\n            if (0) hm_cc(pkt[2], pkt[3]);'),   # host mode's lights
 ('main.c', 'else if (cin >= 0x4 && cin <= 0x7) for (uint8_t i = 0; i < n; i++) midi_in_byte', 'else for (uint8_t i = 0; i < n; i++) midi_in_byte'),   # FL Studio mode
 ('main.c', 'else if (cin >= 0x4 && cin <= 0x7) for (uint8_t i = 0; i < n; i++) if (hm_byte', 'else for (uint8_t i = 0; i < n; i++) if (hm_byte'),   # host mode
 ('main.c', '    if (flm && !flm_host_ok((uint8_t)h.cmd)) return;', '    (void)flm_host_ok;'),
 ('main.c', '    return cmd == HC_HELLO || cmd == HC_CRASH', '    return cmd == HC_HOSTM || cmd == HC_HELLO || cmd == HC_CRASH'),
 ('main.c', '    else { menu_edit = !menu_edit; if (!menu_edit) menu_edit_done(m); }', '    else menu_edit = !menu_edit;'),
 ('main.c', '    ident_restart = G.start_as != usb_ident;', '    ident_restart = G.start_as != start_as_boot;'),
 ('main.c', '    if (G.start_as != start_as_boot) { save_force = true; edited_global(); start_as_boot = G.start_as; }', '    if (0) { }'),
 ('main.c', '        if (ident_restart && !unsaved() && !global_dirty) NVIC_SystemReset();', '        if (ident_restart) NVIC_SystemReset();'),
 ('main.c', '        if (d) out(0xB0, (uint8_t)(HM_FL_KNOB_CC + k), hm_rel(d));', '        if (d) out(0xB0, (uint8_t)(HM_FL_KNOB_CC), hm_rel(d));'),
 ('usb_descriptors.c', '    .idVendor           = 0x09E8,', '    .idVendor           = 0x1209,'),
 ('usb_descriptors.c', 'return usb_ident == USB_FL ? desc_configuration_fl : desc_configuration;', 'return desc_configuration;'),
 ('main.c', 'static uint32_t solo_v;', 'static bool mpcrem; static uint32_t solo_v;'),
 ('main.c', '                if (fire_held(IN_SHIFT)) solo_to(solo_next() ^ (1u << row_trk[row])); else mute_flip(row_trk[row]);', '                mute_flip(row_trk[row]);'),
 ('main.c', '{ if (fire_held(IN_SHIFT)) solo_to(solo_next() ^ (1u << row_trk[m])); else mute_flip(row_trk[m]); }', '{ mute_flip(row_trk[m]); }'),
 ('main.c', '        if (row >= 0 && (mode == MODE_NOTE || mode == MODE_DRUM || mode == MODE_CHORD)) continue;', '        if (row >= 0 && (mode == MODE_NOTE || mode == MODE_CHORD)) continue;'),
 ('main.c', 'static inline bool muted(int t) { return solo_v ? !((solo_v | mom_v) >> t & 1) : mute_bit(t); }', 'static inline bool muted(int t) { return solo_v ? !(solo_v >> t & 1) : mute_bit(t); }'),   # v0.41 a held track unheard
 ('main.c', '        if (mute_bit(t)) toggle_mute(t);\n        edited_global();', '        if (muted(t)) toggle_mute(t);\n        edited_global();'),
 ('main.c', '    mute_apply(g);                                  /* v0.40', '    /* v0.40'),
 ('main.c', '    if (!(playing || ext_playing)) mute_apply(0);', '    (void)0;'),
 ('main.c', ' || !mute_due(G.mute_timing % MT_N, g)) return;', ') return;'),
 ('main.c', '    if (mutes_wait()) { pend_flip ^= 1u << t; dirty = true; return; }', '    if (0) { pend_flip ^= 1u << t; dirty = true; return; }'),
 ('main.c', 'return (playing || ext_playing) && G.mute_timing % MT_N != MT_NOW;', 'return playing && G.mute_timing % MT_N != MT_NOW;'),
 ('main.c', '            else if (row == 1) mute_all(true);', '            else if (row == 1) mute_all(false);'),
 ('main.c', '    for (int t = 0; t < TRACKS; t++) mute_set(t, on);', '    for (int t = 0; t < TRACKS; t++) mute_set(t, true);'),
 ('main.c', 'solo_to(!sv ? b : (sv & b) ? 0 : sv | b);', 'solo_to(sv ^ b);'),   # v0.41 SHIFT + a soloed one must end the solo
 ('main.c', '            else mute_flip(t);\n', '            else toggle_mute(t);\n'),
 ('main.c', '            else if (sv & b) solo_to(sv & ~b);', '            else if (sv & b) mute_flip(t);'),
 ('main.c', '            else if (sv) mom_v |= b;', '            else if (sv) mute_flip(t);'),
 ('main.c', 'for (int i = 0; i < n; i++) midi_send3((uint8_t)(0x90 | ch), nt[i], vel);', 'for (int i = 0; i < 1; i++) midi_send3((uint8_t)(0x90 | ch), nt[i], vel);'),
 ('main.c', 'if (rec_arm) for (int i = 0; i < n; i++) record_step(t, nt[i], lv, 0, now, (uint16_t)(pad + 1));', 'if (rec_arm) record_step(t, nt[0], lv, 0, now, (uint16_t)(pad + 1));'),
 ('main.c', 'live[pad].n3 = (uint8_t)(n > 2 ? nt[2] + 1 : 0); live[pad].n4', 'live[pad].n3 = 0; live[pad].n4'),
 ('main.c', '                cslot_make(slot_cap, slot_cap_n, s4);\n', ''),
 ('main.c', 'if (slot_held >= 0 && slot_cap_n < 4) slot_cap[slot_cap_n++] = nt[0];', 'if (0) slot_cap[slot_cap_n++] = nt[0];'),
 ('main.c', 'return G.key_scale ? (G.key_scale - 1) % KEY_SCALES : KEY_DEFAULT_SCALE;', 'return G.key_scale % KEY_SCALES;'),
 ('main.c', '        scr_lines(L);\n    } else if (mode == MODE_FADER', '        scr_lines(L); draw_text(0, 28, "MUTE", 2);\n    } else if (mode == MODE_FADER'),   # the old overflow
 ('main.c', '"1 clear (+ back)", "2 mute all (+ back)"', '"1 clear (+ back)", "2 mute all"'),
 ('main.c', 'cat(cat(tl, "4 timing: "), TM[G.mute_timing % MT_N]);', 'cat(cat(tl, "4 timing: "), TM[0]);'),
 ('main.c', '                if (kn < 0) continue;', '                (void)0;'),
 ('main.c', 'uint8_t mgrp[16];', 'uint8_t mgrp[17];'),
 ('main.c', 'if (row >= 0 && (mode == MODE_NOTE || mode == MODE_DRUM || mode == MODE_CHORD)) continue;', 'if (row >= 0 && (mode == MODE_NOTE || mode == MODE_DRUM)) continue;'),
 ('main.c', '    if (m != MODE_CHORD) slot_held = -1;\n', ''),
 # v0.47
 ('main.c', 'else if (step_mod()) { scroll_tracks(d * VIEW_ROWS); step_used = true; }', 'else if (step_mod()) { scroll_tracks(d); step_used = true; }'),
 ('main.c', 'else if (step_mod()) { scroll_tracks(d * VIEW_ROWS); step_used = true; }', 'else if (step_mod()) { scroll_tracks(d * VIEW_ROWS); }'),
 ('main.c', '{ jump_tracks(); step_used = true; }', '{ jump_tracks(); }'),
 ('main.c', 'view_top = view_top < DTRACKS + XTRACKS ? DTRACKS + XTRACKS : 0;', 'view_top = view_top ? 0 : DTRACKS;'),
 ('main.c', 'if (step_down && !step_used && mode == MODE_STEP', 'if (step_down && mode == MODE_STEP'),
 # v0.49c (public issue 7): STEP in the song editor
 ('main.c', '            if (mode == MODE_STEP && song_edit) { song_edit = false; trkvol = false; step_used = true; dirty = true; break; }', '            '),
 ('main.c', 'if (mode == MODE_STEP && song_edit) { song_edit = false; trkvol = false; step_used = true;', 'if (mode == MODE_STEP && song_edit) { trkvol = false; step_used = true;'),
 ('main.c', 'if (mode == MODE_STEP && song_edit) { song_edit = false; trkvol = false; step_used = true; dirty = true; break; }', 'if (mode == MODE_STEP && song_edit) { song_edit = false; trkvol = false; dirty = true; break; }'),
 ('main.c', 'G.bank_view[G.knob_bank & 3] = (uint8_t)(1 + view_top); touched_global(); }', 'touched_global(); }'),
 ('main.c', 'if (kctx() == KC_STEP && mode != MODE_FADER) bank_view_apply(); }', '}'),
 ('main.c', '    bank_view_apply();                          /* v0.47 the track view', '    /* v0.47 the track view'),
 ('main.c', 'DTRACKS + XTRACKS, DTRACKS + XTRACKS + 4};', 'DTRACKS, DTRACKS + 4};'),
 ('main.c', 'sizeof(global_t) == 920', 'sizeof(global_t) == 868'),
 # v0.46
 ('main.c', 'int c = G.song_cur % 8; return c ? G.songx_pat[c - 1] : G.song_pat; }', 'return G.song_pat; }'),
 ('main.c', '                G.song_cur = (uint8_t)(c - 8); song_sel = 0;', '                song_sel = 0;'),
 ('main.c', ': DTRACKS + (G.kb_track + 1 + r) % MTRACKS; }', ': kb_track(); }'),
 ('main.c', '        draw_text(0, 46, buf, 1);                   /* v0.46', '        draw_text(50, 37, buf, 1);                   /* v0.46'),
 # v0.45 PATTERN/SONG = launcher + songs, DRUM again / SHIFT + DRUM = tap, 8 drum groups, accent mode, 2 keyboards, SELECT = channel
 ('main.c', '                G.song_on = !G.song_on;\n                queued_pat = -1; chain_n = 0;', '                queued_pat = -1; chain_n = 0;'),
 ('main.c', '            if (ps_down && !ps_used) {', '            if (ps_down) {'),   # letting go after a chain opens the song editor / host mode
 ('main.c', '    if (m != MODE_STEP) { song_edit = false; trkvol = false; }', '    if (m != MODE_STEP) { song_edit = false; }'),
 ('main.c', '            if (fire_held(IN_SHIFT)) tap_tempo();\n            else set_mode(uni_note_next(mode, drum_last', '            if (fire_held(IN_SHIFT) || mode == MODE_DRUM) tap_tempo();\n            else set_mode(uni_note_next(mode, drum_last'),
 ('main.c', '        if (!down && idx == UNI_EDIT_BTN && mode == MODE_UNI) uni_edit_end();', ''),
 ('main.c', 'led_set(LED_DRUM_Y, mode == MODE_DRUM ? 7 : mode', 'led_set(LED_DRUM_Y, mode'),
 ('main.c', 'key_triad(base, sc, p, out);', 'key_triad(base, sc, p + 1, out);'),
 ('main.c', 'return key_deg_note(key_base(key_root(), crow_base(k) + 11), key_sc(), d);', 'return key_deg_note(crow_base(k), key_sc(), d);'),
 ('main.c', ': song_edit ? 7 : 0);   /* v0.51', ': 0);   /* v0.51'),
 ('main.c', 'led_set(LED_PATSONG_G, G.song_on ? 7 : 0);', 'led_set(LED_PATSONG_G, 0);'),
 ('main.c', 'held_row >= 0 && mode == MODE_STEP && !song_edit && !trkvol', 'held_row >= 0 && !song_edit && !trkvol'),
 ('main.c', '                dpage = idx == IN_GRID_R ? 1 : 0;', '                dpage = 0;'),
 ('main.c', 'static inline int grid_at(int c) { return dpage * 4 + c / 4; }', 'static inline int grid_at(int c) { return c / 4; }'),
 ('main.c', 'return g < 4 ? &G.grid_chan[g] : &G.grid_chan2[(g - 4) & 3];', 'return &G.grid_chan[g & 3];'),
 ('main.c', 'accent_on = !accent_on; status_brief', 'status_brief'),
 ('main.c', 'uint8_t vel = accent_on ? LIVE_ACCENT : LIVE_VEL, note, ch;', 'uint8_t vel = LIVE_VEL, note, ch;'),
 ('main.c', 'steps_set(CURPAT, t, s, accent_on ? LV_ACCENT : LV_NORMAL,', 'steps_set(CURPAT, t, s, LV_NORMAL,'),
 ('main.c', 'int nn = kbd_note(r, kbd_deg(c));', 'int nn = kbd_note(r / 2, kbd_deg(c));'),
 ('main.c', 'static inline int kbd_deg(int c) { return c - 8; }', 'static inline int kbd_deg(int c) { return c - 9; }'),
 ('main.c', 'if (fire_held(IN_ALT) || pick_on) { mchan_step(cpick ? crow_track(cpick - 1) : kb_track(), d); edited_global(); }', 'if (fire_held(IN_ALT) || pick_on) { mchan_step(kb_track(), d); edited_global(); }'),
 ('main.c', '            if (pick_on) { pick_on = false; status_brief("done"); dirty = true; }\n', ''),
 ('main.c', '    pick_on = false;                                /* v0.48: nor does a DRUM / CHORD pick */\n', ''),
 ('main.c', 'grid_sel = grid_at(c); pick_on = true;', 'grid_sel = grid_at(c);'),
 ('main.c', 'if (cpick) kbd_oct_step(cpick - 1, s1); else ch_oct_step(s1);', 'ch_oct_step(s1);'),
 ('main.c', 'if (fire_held(IN_ALT)) { cpick = c >= 8 ? r + 1 : 0; pick_on = true; dirty = true; continue; }', 'if (fire_held(IN_ALT)) { cpick = c >= 8 ? r + 1 : 0; pick_on = true; dirty = true; }'),
 ('main.c', 'int c = grid_chan(grid_sel) + d; *grid_chan_p(grid_sel) = (uint8_t)(c < 1 ? 1 : c > 16 ? 16 : c); edited_global();', 'edited_global();'),
 ('main.c', 'if (p > len || (p == len && len > 7)) return 0;', 'if (p > 7) return 0;'),
 # v0.44 CHORD mode rebuilt; the key page and NOTE layouts gone
 ('main.c', 'G.key_scale = (uint8_t)(i + 1);', 'G.key_scale = (uint8_t)i;'),
 ('main.c', 'G.ch_inv = (uint8_t)((G.ch_inv + 1) % 4);', 'G.ch_inv = 0;'),
 ('main.c', 'int o2 = ch_oct() + (c == 7 ? 1 : -1);', 'int o2 = ch_oct() + (c == 7 ? -1 : 1);'),
 ('main.c', 'G.root_hi = (uint8_t)(r == 1 && c == 7);', 'G.root_hi = 0;'),
 ('main.c', 'PIANO_BLACK[8] = {-1, 1, 3, -1, 6, 8, 10, -1};', 'PIANO_BLACK[8] = {-1, 1, 3, -1, 5, 8, 10, -1};'),
 ('main.c', 'return key_grid_note(0, 4, kb_base()', 'return key_grid_note(0, 3, kb_base()'),
 ('main.c', 'for (int k = 0; k < (n > 1 ? G.ch_inv % 4 : 0); k++) {', 'for (int k = 0; k < 0; k++) {'),
 ('main.c', '+ 12 * ch_oct() + (G.root_hi ? 12 : 0);', '+ 12 * ch_oct();'),
 ('main.c', 'Gn = B = k > 7 ? 7 : k;', 'Gn = k > 7 ? 7 : k;'),
 ('main.c', 'Gn = IG[G.ch_inv % 4][0]; R = B = IG[G.ch_inv % 4][1];', 'Gn = 7; R = B = 0;'),
 ('main.c', 'else { R = 1; B = 2; }', 'else { Gn = 1; B = 1; }'),
 ('main.c', 'pad == 2 * 16 + (slot_held - CH_DIATONIC)) {', 'pad == 3 * 16 + (slot_held - CH_DIATONIC)) {'),
 ('main.c', 'memset(G.cslot[slot_clr], 0, 3); G.cslot4[slot_clr] = 0;', 'G.cslot4[slot_clr] = 0;'),
 ('main.c', 'G.cslot4[slot_clr] = 0; edited_global();', 'edited_global();'),
 # v0.51b 7ths
 ('main.c', 'else if (ctl_held_long(slot_clr_ms, ms_ticks)) {', 'else {'),   # a tap clears again
 ('main.c', '|| !fire_held(IN_SHIFT) || !fire_held(pad_of_input(2 * 16 + slot_clr))) slot_clr = -1;', ') slot_clr = -1;'),   # clears after letting go
 ('main.c', 'n = fire_held(IN_SHIFT) && out[3] < 127 ? 4 : 3;', 'n = 3;'),
 ('main.c', 'int q = chord_q, k = live', 'int q = key_quality(nt), k = live'),
 ('main.c', '            set_mode(picker_on() ? MODE_NOTE : uni_note_next(mode, note_last, MODE_NOTE, MODE_CHORD));\n            break;', '            break;'),
 ('main.c', 'led_set(LED_NOTE_Y, mode == MODE_NOTE ? 7 : mode == MODE_CHORD ? (((ms_ticks / 300) & 1) ? 7 : 2) : mode == MODE_STEP && audition_on ? 4 : 1);', 'led_set(LED_NOTE_Y, mode == MODE_NOTE ? 7 : 1);'),
 # v0.43 4-note chords
 ('main.c', '        solo_to(solo_snap);\n', ''),   # back would not bring the solo back
 ('main.c', '    for (int t = 0; t < TRACKS; t++) mute_set(t, on);\n    solo_to(0);', '    for (int t = 0; t < TRACKS; t++) mute_set(t, on);'),
 ('main.c', 'if (p == CURPAT) R = Gn = B = 7;', 'if (p == CURPAT) pat_rgb(p, 7, &R, &Gn, &B);'),
 ('main.c', ' else if (!v.ch4) v.ch4 = (int8_t)iv;', ''),
 ('main.c', ' sv.ch3 = CHORDS[ci].b; sv.ch4 = CHORDS[ci].c;', ' sv.ch3 = CHORDS[ci].b;'),
 ('main.c', '{"maj7", 4, 7, 11}', '{"maj7", 4, 11, 0}'),
 ('main.c', 'G.cslot[i][2], G.cslot4[i]};', 'G.cslot[i][2], 0};'),
 ('main.c', 'slot_cap_n < 4) slot_cap', 'slot_cap_n < 3) slot_cap'),
 ('main.c', ' || live[q].n4 == ns[i] + 1)) other = true;', ')) other = true;'),
 ('main.c', 'v.ch2 = v.ch3 = v.ch4 = 0; v.vel = vel;', 'v.ch2 = v.ch3 = 0; v.vel = vel;'),
 # v0.42 PATTERN/SONG = tap tempo + info / mapping, pad velocity, no song mode
 ('main.c', 'i == 2 ? KB_PADVEL : i - 2);', 'i - 2);'),
 ('main.c', '    if (f >= 1 && f <= KB_PADVEL) return f;', '    if (f >= 1 && f <= KB_TEMPO) return f;'),
 ('main.c', '#define LIVE_VEL pad_velocity()', '#define LIVE_VEL 100'),
 ('main.c', 'G.pad_vel >= 1 && G.pad_vel <= 127 ? G.pad_vel : 100;', 'G.pad_vel;'),
 ('main.c', '    if (chain_n && chain_left <= 0) return chain[(chain_i + 1) % chain_n];', ''),
 # v0.41 MUTE mode: choke groups, the launcher, chains, mute all
 ('main.c', '    choke(t);                                   /* v0.41', '    /* v0.41'),
 ('main.c', '        if (u == t || mgrp_get(G.mgrp, trk_disp(u)) != gi) continue;', '        if (u == t) continue;'),
 ('main.c', 'if (offs[i].live && offs[i].tk1 == u + 1) {', 'if (offs[i].live) {'),
 ('main.c', 'ratq[q].gate_us = gate; ratq[q].tk1 = (uint8_t)(t + 1);', 'ratq[q].gate_us = gate; ratq[q].tk1 = 1;'),
 ('main.c', 't < DTRACKS + MTRACKS ? t + XTRACKS : t - MTRACKS; }', 't < DTRACKS + MTRACKS ? t + MTRACKS : t - XTRACKS + 1; }'),
 ('main.c', '        chain_left--;\n', ''),
 ('main.c', 'chain_i = (chain_i + 1) % chain_n;', 'chain_i = chain_i + 1 < chain_n ? chain_i + 1 : chain_i;'),   # must loop
 ('main.c', 'if (tlen(p, t) > m && steps_track_used(p, t)) m = tlen(p, t);', 'if (tlen(p, t) > m) m = tlen(p, t);'),
 ('main.c', '        if (run && how == 0) queued_pat = p == CURPAT ? -1 : p;', '        if (run) queued_pat = p == CURPAT ? -1 : p;'),   # ALT must not wait
 ('main.c', 'launch(p, ch ? 1 : fire_held(IN_ALT) ? 2 : 0);', 'launch(p, fire_held(IN_ALT) ? 2 : 0);'),
 ('main.c', '                if (ch) ps_used = true;\n', ''),   # a chain's let-go would also open the song editor
 ('main.c', '    if (!copy) chain_n = 0;                         /* v0.41', '    /* v0.41'),
 ('main.c', '    mute_snap = now; solo_snap = sv; snap_kind = on ? 1 : 2;', '    solo_snap = sv; snap_kind = on ? 1 : 2;'),
 ('main.c', '                if (i >= 0 && (mom_v >> vtrack(i) & 1)) { mom_v &= ~(1u << vtrack(i)); dirty = true; }', '                (void)0;'),
 ('main.c', '            cg_cur = (cg_cur - 1 + (d > 0 ? 1 : 7)) % 8 + 1;', '            cg_cur = cg_cur % 8 + 1;'),
 ('main.c', '    status_brief(undo_msg);\n', '    strcpy(status_line, undo_msg);\n'),   # v0.40g: the undo message would stay
 # v0.40f: hold a row + ALT = clear that track
 ('main.c', '{ row_clear(CURPAT, held_row_t); held_row_turned = true; }', '{ row_clear(CURPAT, held_row_t); }'),   # the release would also mute
 ('main.c', '    undo_begin(p, false);\n    if (held_notes[t].n)', '    if (held_notes[t].n)'),   # no undo
 ('main.c', 'for (int s = 0; s < ST_MAXSTEPS; s++) if (steps_get(p, t, s) & 3)', 'for (int s = 0; s < 16; s++) if (steps_get(p, t, s) & 3)'),
 ('main.c', '    edited_pattern(p);\n    char *o = cat(msg', '    char *o = cat(msg'),   # never saved
 ('main.c', 'fire_held(IN_ALT) ? 7 : row_clear_ok() ? (((ms_ticks / 300) & 1) ? 7 : 1) : 1);', 'fire_held(IN_ALT) ? 7 : 1);'),
 # v0.49 REC records what was played
 ('steps.h', '#define ST_MEL_SIZE 11u', '#define ST_MEL_SIZE 9u'),
 ('steps.h', '#define ST_DRUM_SIZE 5u', '#define ST_DRUM_SIZE 4u'),   # drums lose their start
 ('main.c', 'if (v.held && nr == 1 && !roll_c1[t]) gate', 'if (v.held && !roll_c1[t]) gate'),   # ratchets stretched
 ('main.c', 'if (v.held && nr == 1 && !roll_c1[t]) gate', 'if (0) gate'),   # held times never play
 ('main.c', 'uint32_t dly = v.off && !hold_of(v.cond) ? units_us(v.off, cur_step_us()) : 0;', 'uint32_t dly = 0;'),   # always on the grid
 ('main.c', 'uint32_t dly = v.off && !hold_of(v.cond) ?', 'uint32_t dly = v.off ?'),   # a TIE gets an end
 ('main.c', '        if (!dly) add_off(notes[i], ch, now + gate, (uint8_t)(t + 1));', '        add_off(notes[i], ch, now + gate, (uint8_t)(t + 1));'),   # ends before it starts
 ('main.c', 'ratq[q].at_us = now + dly + (uint32_t)k * sub;', 'ratq[q].at_us = now + (uint32_t)k * sub;'),
 ('main.c', 'if (muted(t)) { if (held_notes[t].n) play_release(&held_notes[t], &OUT); continue; }', 'if (muted(t)) { continue; }'),   # a mute leaves a TIE hanging
 ('main.c', 'G.rec_loose ? loose_step(r, tr, S, W, now, &off) :', 'G.rec_loose ? r :'),   # quantize off does nothing
 ('main.c', '            v.off = off; v.held = 0; v.cond &= 0x0F;', '            v.off = off; v.cond &= 0x0F;'),   # an old held time survives a re-record
 ('main.c', '            v.off = off; v.held = 0; v.cond &= 0x0F;', '            v.off = off; v.held = 0;'),   # a recorded note keeps an old TIE
 ('main.c', 'v.vel = vel; v.off = off;', 'v.vel = vel;'),   # drums always on the grid
 ('main.c', '        if (ok && key) rec_pend_add(key, t, P, s, note, now);\n', ''),
 ('main.c', '    if (iv && iv != v.ch2 && iv != v.ch3 && iv != v.ch4) return;', '    (void)iv;'),   # writes over a re-recorded step
 ('main.c', '    if (v.held >= u) return;\n', ''),   # a chord's short note wins
 ('main.c', '(uint32_t)tlen(P, t) * 128u);', 'ST_HELD_MAX);'),   # longer than a loop
 ('main.c', '        rec_finish(old, now); f = old;', '        return;'),   # a full table drops notes
 ('main.c', '        if (rec_held(t, CURPAT, track_pos(t, gp), now)) continue;', ''),   # plays over the held note
 ('main.c', '            else rec_finish(i, now);', ''),   # a lost note-off silences the step for good
 ('main.c', '    rec_release((uint16_t)(pad + 1), us_now());', '    (void)0;'),   # pads never set a length
 ('main.c', 'record_step(kb_track(), note, vel == LIVE_ACCENT ? LV_ACCENT : LV_NORMAL, 0, now, (uint16_t)(pad + 1));', 'record_step(kb_track(), note, vel == LIVE_ACCENT ? LV_ACCENT : LV_NORMAL, 0, now, 0);'),
 ('main.c', '(pkt[0] & 0xF) == 0x8 || ((pkt[0] & 0xF) == 0x9 && !pkt[3])', '(pkt[0] & 0xF) == 0x8'),   # a velocity-0 note-on ignored
 ('main.c', '((uint16_t)(0x800u | (uint16_t)(c) << 7 | (n)))', '((uint16_t)(0x100u | (uint16_t)(c) << 7 | (n)))'),   # channels 1 / 3 collide
 ('main.c', '    for (int i = 0; i < NRECP; i++) if (recp[i].key) rec_finish(i, us_now());', '    (void)recp;'),
 ('main.c', '            sv.held = 0;                            /* v0.49', '            /* v0.49'),   # the gate knob does nothing on a recorded note
 ('main.c', '{"Quantize",    0, MK_ENUM,   2, &G.rec_loose, .names = NM_QUANT},', '{"Quantize",    2, MK_ENUM,   2, &G.rec_loose, .names = NM_QUANT},'),   # back on Playing
 # v0.49 UNIVERSAL (issue 5)
 ('main.c', 'if (row >= 0 && mode == MODE_UNI) { uni_button(row, down); continue; }', 'if (row >= 0 && mode == MODE_UNI) continue;'),   # buttons dead again
 ('main.c', '        if (row >= 0 && !down && ubr[row].on) uni_btn_off(row);', ''),   # a held button never ends
 ('main.c', 'ubtn_tog[page][0] = ubtn_tog[page][1] = 0;', ''),   # toggles survive a host rewrite
 ('main.c', '(key < 2 * UNI_PADS || key >= 2 * UNI_BTN_VPAD)) uni_latch_off', '(key < 2 * UNI_PADS)) uni_latch_off'),   # an edited button's latch hangs
 ('main.c', '        if (rel != UREL_NONE) { ubr[r].on = 1;', '        if (0) { ubr[r].on = 1;'),   # a hold never releases
 ('main.c', '            uni_ed = 2; uni_ed_idx = UNI_SEL_SLOT;', '            (void)0;'),   # ALT + SELECT edits nothing
 ('main.c', 'if (uni_knob_get(G.uni_page, UNI_SEL_SLOT, &kn)) midi_sendn(', 'if (0) midi_sendn('),   # SELECT sends nothing
 ('main.c', 'G.uni_page = (uint8_t)np; touched_global(); pop_kind = 3; pop_ms = ms_ticks; }', 'G.uni_page = (uint8_t)np; touched_global(); }'),   # no page popup
 # v0.49b NOTE SELECT back + each light written once + each mode button reopens its last view
 ('main.c', '            if (!hostm) continue;\n', ''),   # port 3 heard while host mode is off
 ('main.c', 'if (pkt[0] >> 4 == 2) {', 'if (pkt[0] >> 4 == 3) {'),   # port 3 goes to the DAW side
 ('main.c', '    uint8_t pkt[4] = {(uint8_t)(2u << 4 | a >> 4), a, b, c};', '    uint8_t pkt[4] = {(uint8_t)(0u << 4 | a >> 4), a, b, c};'),   # host mode talks on port 1
 ('main.c', 'hostm = true; hostm_seen = ms_ticks; hostm_kept = false;', 'hostm = true; hostm_seen = ms_ticks; hostm_kept = true;'),   # menu entry timed out
 ('main.c', 'if (hostm) { hostm_seen = ms_ticks; hostm_kept = true; }', 'if (hostm) { hostm_seen = ms_ticks; }'),   # keep-alive never arms the timeout
 ('usb_descriptors.c', '#define MIDI_CABLES 3', '#define MIDI_CABLES 2'),   # two ports again
 ('main.c', '{ dawm_view ^= 1; dirty = true; }', '{ dawm_view = 0; dirty = true; }'),   # PERFORM only = faders again
 ('main.c', '    if (m == MODE_MUTE || m == MODE_FADER) perf_last = m;\n', ''),   # PERFORM forgets FADERS
 ('main.c', '    if (m == MODE_NOTE || m == MODE_CHORD) note_last = m;\n', ''),   # NOTE forgets CHORD
 ('main.c', '{ song_edit = false; trkvol = false; } else trkvol = trkvol_last;', '{ song_edit = false; trkvol = false; }'),   # STEP forgets the track faders
 ('main.c', '    if (mode == MODE_STEP && !song_edit) trkvol_last = trkvol;   /* v0.49b', '    /* v0.49b'),   # never remembered
 ('main.c', 'G.m_chan[t - DTRACKS] = (uint8_t)(c < 1 ? 1 : c > 16 ? 16 : c);\n            edited_global();\n        } else if (mode == MODE_UNI && fire_held', 'G.kb_track = 0;\n            edited_global();\n        } else if (mode == MODE_UNI && fire_held'),   # ALT + SELECT no longer the channel
 ('main.c', '    led_set(LED_ROW_G[0], lv16_on ? 7 : 1);         /* the top row button = 16 levels: lit while on */\n', '    led_set(LED_ROW_G[0], lv16_on ? 7 : 1);         /* the top row button = 16 levels: lit while on */\n    led_set(LED_GRID_L, 0);\n'),   # paint_drums writes GRID again
 ('main.c', '        led_set(LED_GRID_L, 2); led_set(LED_GRID_R, 2); led_set(LED_PAT_UP, 2); led_set(LED_PAT_DN, 2);\n    } else {\n        led_set(LED_PLAY_G, run ? 7 : 0);', '        led_set(LED_GRID_L, 2); led_set(LED_GRID_R, 2); led_set(LED_PAT_UP, 2); led_set(LED_PAT_DN, 2);\n    }\n    {\n        led_set(LED_PLAY_G, run ? 7 : 0);'),   # the general lights after DAW's again
 # v0.51 the button reorg
 ('main.c', '                || (e == (IN_PATSONG | 0x80) && !fire_held(IN_SHIFT) && !fire_held(IN_ALT))) { hostm', '                ) { hostm'),   # PATTERN/SONG does not leave host mode
 ('main.c', ' || e == (IN_PATSONG | 0x80)) { dawm_leave();', ') { dawm_leave();'),   # nor DAW mode
 ('main.c', '    if (dawm || hostm || paintm) return;\n    if (!tud_midi_mounted()) { menu_toast_set("no computer"); return; }\n    back_here();', '    if (dawm || hostm || paintm) return;\n    if (!tud_midi_mounted()) { menu_toast_set("no computer"); return; }'),   # DAW mode forgets where it came from
 ('main.c', '    go_back();                                      /* v0.51', '    /* v0.51'),   # host mode comes back anywhere
 ('main.c', 'return bar_msgs && tud_midi_mounted(); }', 'return tud_midi_mounted(); }'),   # host mode with nobody there
 ('main.c', '            hostm_look();\n', ''),   # v0.51b the host's first lights land on the sequencer's
 ('main.c', '    if (hostm_wait != 2) return;\n', ''),   # every message wipes the lights
 ('main.c', 'if (hostm_wait && ms_ticks - hostm_seen >= 100) {', 'if (0) {'),   # a silent host: the sequencer's picture stays
 ('main.c', 'hostm_wait = 2; ps_down = false;', 'hostm_wait = 2; leds_clear(); ps_down = false;'),   # the dark moment is back
 ('main.c', '        count_tick(now);\n', ''),   # the count-in never ends
 ('main.c', '    if (count_n) paint_count();  ', '    if (0) paint_count();  '),   # no squares
 ('main.c', '    if (paintm && fire_held(IN_SHIFT)) paint_pal(paint_cur); ', '    '),
 ('main.c', '            else if (pm_view) pm_color(pad);\n', ''),
 ('main.c', '            if (pm_view) continue;  ', '            '),
 ('main.c', '    paintm = pm_view = false;\n    go_back();\n', '    paintm = pm_view = false;\n'),
 ('main.c', 'recol(UC_OTHER - key_class(key_root(), key_sc(), n), &R, &Gn, &B); }', '}'),
 ('main.c', '            if (c < 8 && !(r < 2 && sh)) recol(', '            if (0) recol('),
 ('main.c', 'G.ui_col[UC_GRID + g] ? FAD_RGB[(G.ui_col[UC_GRID + g] - 1) & 15] : GRID_RGB[g];', 'GRID_RGB[g];'),
 ('main.c', 'else paint_convert(r, paint_saved[ps]);', 'else memcpy(paint_saved[ps], r, PAINT_LEN_V37);'),   # old paintings in wrong colours
 # v0.52 a pattern from a computer
 ('main.c', '    if (undo_len[b] || at + n / 2 > UNDO_MAX) return false;', '    if (undo_len[b]) return false;'),   # past the buffer's end
 ('main.c', '    if (undo_len[b] || at + n / 2 > UNDO_MAX) return false;', '    if (at + n / 2 > UNDO_MAX) return false;'),   # mixed with an edit's snapshot
 ('main.c', '    if (undo_len[b] || len > UNDO_MAX) return false;', '    if (len > UNDO_MAX) return false;'),
 ('main.c', '    undo_pat = -1;                                  /* damaged', '    /* damaged'),   # SHIFT + REC would try the damaged one again
 ('main.c', '    memcpy(m, H, sizeof H);\n', ''),
 ('main.c', 'if (f >= G.fad_n || k > 1) continue;', 'if (f >= G.fad_n || k == 3) continue;'),
]
_k, _n = map(int, SHARD.split('/')); M = M[_k::_n]
red = 0
for fn, a, b in M:
    p = os.path.join(d, fn); s = open(p, encoding="utf-8", newline="").read()
    sn = s.replace("\r\n", "\n")
    if a not in sn: print("NOT APPLIED:", a[:60]); continue
    open(p, "w", encoding="utf-8", newline="").write(sn.replace(a, b, 1))
    r = subprocess.run([sys.executable, os.path.join(d, "wiring_test.py")], capture_output=True, text=True)
    ok = r.returncode != 0; red += ok
    print("red  " if ok else "GREEN", a[:70].replace("\n", " "))
    open(p, "w", encoding="utf-8", newline="").write(s)
print(f"{red}/{len(M)} mutations red")
shutil.rmtree(d)
sys.exit(0 if red == len(M) else 1)   # a survivor (or a mutation that did not apply) fails the run
