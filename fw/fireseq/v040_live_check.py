"""Live check for v0.40 (second views, the key page, CHORD mode, MUTE mode, solo), run on the Pi with the Fire on it.
    python3 -B v040_live_check.py <the flashed .elf>

Everything goes through the Fire's own code: buttons / pads pressed by host command 20 (fire_press.py), state read back
from RAM (09 peek), the notes it plays read off its USB port. Leaves the Fire as it found it: the key, the mutes, the
mute timing, a chord slot (the first empty one) and mute group 1 are put back (it says so if none is free).
Run it stopped, in STEP mode, with nobody touching the Fire."""
import os, re, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
try:
    import orc1_midisafe; orc1_midisafe.install()
except Exception:
    pass
import mido
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midi_retry  # noqa: F401  (a port vanishing mid-listing)

ELF = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
PRESS = os.path.join(HERE, "fire_press.py") if os.path.exists(os.path.join(HERE, "fire_press.py")) else os.path.expanduser("~/fire_fw/fire_press.py")
HDR = [0x7D, 0x4F, 0x52, 0x43]
ok_all = True


def check(cond, label):
    global ok_all
    ok_all &= bool(cond)
    print(("  ok   " if cond else "  FAIL ") + label)


# ---- global_t offsets, compiled from main.c's own definition ----
src = open(os.path.join(HERE, "main.c"), encoding="utf-8").read()
end = src.index("} global_t;")
start = src.rindex("typedef struct", 0, end)
defs = "\n".join(l for l in src.splitlines() if re.match(r"#define [A-Z_0-9]+ +[\w() +*-]+\s*(/\*.*)?$", l))
fields = ["bpm", "knob_bank", "kb_fn", "pad_vel", "note", "chan", "cur_pat", "mute_bits", "m_mute", "x_mute", "kb_track", "kb_base", "m_chan", "key_root", "key_scale", "note_layout", "trk_lvl", "x_trk_lvl",
          "mute_timing", "crow_trk", "crow_oct", "cslot", "mgrp", "cslot4", "ch_oct", "ch_inv", "root_hi", "song_on", "song_cur", "knob_bank", "bank_view", "m_chan", "grid_chan2", "grid_base2", "grid_chan"]
c = ("#include <stdio.h>\n#include <stdint.h>\n#include <stdbool.h>\n#include <stddef.h>\n#define CH_SLOTS 8\n" + defs + "\n"
     + src[start:end] + "} global_t;\nint main(void){" + "".join(f'printf("{f} %zu\\n", offsetof(global_t, {f}));' for f in fields)
     + 'printf("size %zu\\n", sizeof(global_t));return 0;}\n')
d = tempfile.mkdtemp()
open(os.path.join(d, "o.c"), "w").write(c)
r = subprocess.run(["gcc", "-w", "-o", os.path.join(d, "o"), os.path.join(d, "o.c")], capture_output=True, text=True)
if r.returncode:
    sys.exit("offset probe did not compile:\n" + r.stderr[:2000])
OFF = {k: int(v) for k, v in (l.split() for l in subprocess.run([os.path.join(d, "o")], capture_output=True, text=True).stdout.splitlines())}
nm = subprocess.run(["arm-none-eabi-nm", "-S", ELF], capture_output=True, text=True).stdout
S, SZ = {}, {}
for l in nm.splitlines():
    p = l.split()
    if len(p) == 4:
        S.setdefault(p[3], int(p[0], 16)); SZ.setdefault(p[3], int(p[1], 16))
if SZ.get("G") != OFF["size"]:
    sys.exit(f"global_t size: host {OFF['size']} vs ELF {SZ.get('G')} (not measuring)")
for need in ("mode", "solo_v", "pend_flip", "trkvol"):
    if need not in S:
        sys.exit(f"no symbol {need} in the ELF: not a v0.40 build?")
MODES = {0: "STEP", 1: "NOTE", 2: "DRUM", 3: "FADERS", 4: "UNIVERSAL", 5: "DAW page", 6: "CHORD", 7: "PERFORM"}

port = next(n for n in mido.get_output_names() if "FLAME seq" in n)
o = mido.open_output(port)
i = mido.open_input(next(n for n in mido.get_input_names() if "FLAME seq" in n))


def peek(a):
    for _ in i.iter_pending():
        pass
    o.send(mido.Message("sysex", data=HDR + [0x09] + [(a >> (7 * k)) & 0x7F for k in range(5)]))
    t_end = time.time() + 1
    while time.time() < t_end:
        for m in i.iter_pending():
            if m.type == "sysex" and list(m.data[:5]) == HDR + [0x09]:
                dd = list(m.data)
                return sum((dd[10 + k] & 0x7F) << (7 * k) for k in range(5)) & 0xFFFFFFFF
        time.sleep(0.002)
    raise SystemExit("no 09 reply")


def byte(a):
    return (peek(a & ~3) >> (8 * (a & 3))) & 0xFF


def g(field, k=0):
    return byte(S["G"] + OFF[field] + k)


def mode():
    return byte(S["mode"])


def word(sym):
    return peek(S[sym])


def mute_bit(t):
    if 16 <= t < 24:
        return g("m_mute") >> (t - 16) & 1
    if t >= 24:
        return g("x_mute") >> (t - 24) & 1
    return (g("mute_bits") | g("mute_bits", 1) << 8) >> t & 1


def run(script):
    f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
    f.write(script + "\n"); f.close()
    subprocess.run([sys.executable, "-B", PRESS, "script", f.name], check=True, capture_output=True)
    os.unlink(f.name)


def tap(*names):
    run("\n".join(f"tap {n}" for n in names) + "\nwait 150")


def notes_during(script):
    """run a press script; return the note messages the Fire sent meanwhile: [(on?, note)]"""
    for _ in i.iter_pending():
        pass
    run(script + "\nwait 200")
    time.sleep(0.2)
    out = []
    for m in i.iter_pending():
        if m.type == "note_on" and m.velocity:
            out.append((True, m.note))
        elif m.type in ("note_off", "note_on"):
            out.append((False, m.note))
    return out


def to_step():
    """STEP mode, the steps (NOT track levels: STEP pressed in STEP mode toggles them)"""
    for _ in range(3):
        if mode() == 0 and not byte(S["trkvol"]):
            return
        tap("STEP")


def to_perform():
    """PERFORM mode (the tracks + launcher page)"""
    for _ in range(3):
        if mode() == 7:
            return
        tap("PERFORM")


def levels():
    return [g("trk_lvl", k) for k in range(24)] + [g("x_trk_lvl", k) for k in range(8)]


def key_base(root, near):
    return near - ((near - root) % 12)


# v0.44 CHORD mode's piano (left half, rows 0-1): black keys row 0, white keys row 1 (col 7 = the high C)
BLACK = {1: 1, 3: 2, 6: 4, 8: 5, 10: 6}
WHITE = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}


def root_pad(pc):
    return f"P0.{BLACK[pc]}" if pc in BLACK else f"P1.{WHITE[pc]}"


def scale_pad(i):
    """SHIFT + this pad = scale index i (bottom piano row = 1-8, top = 9-16)"""
    return f"P1.{i}" if i < 8 else f"P0.{i - 8}"


def to_chord():
    for _ in range(4):
        if mode() == 6:
            return
        tap("NOTE")


# ---- what we will put back ----
_open = [k for k in ("paintm", "menu_on", "hostm", "dawm") if k in S and byte(S[k])]
if _open:                                           # (in PAINT mode a row button held SAVES over a painting)
    sys.exit(f"{_open} is on: leave it first (SHIFT + BROWSER / BROWSER)")
orig = {f: g(f) for f in ("key_root", "key_scale", "note_layout", "mute_timing", "ch_oct", "ch_inv", "root_hi")}
orig_mutes = [mute_bit(t) for t in range(32)]
SL = next((k for k in range(8) if not any(g("cslot", 3 * k + j) for j in range(3)) and not g("cslot4", k)), None)   # the first empty chord slot
if SL is None or g("mgrp", 0):
    sys.exit("all 8 chord slots are in use, or T1 / T2 are in a choke group: not touching them (clear one first, or skip this check)")
print("  choke groups at start:", [g("mgrp", k) for k in range(16)])
run("tap STOP\nwait 200")
to_step()
check(mode() == 0 and not byte(S["trkvol"]), "start: STEP mode, the steps")
lv_start = levels()

print("  (loop max since boot, before this check: %d us)" % word("loop_max_us"))
o.send(mido.Message("sysex", data=HDR + [0x07, 1]))   # 07 01: the longest loop pass measured from here
time.sleep(0.3)
for _ in i.iter_pending():
    pass
try:
    vt_was = 0
    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 1. second views ----
    for b, m in (("NOTE", 1), ("DRUM", 2), ("PERFORM", 7)):   # (each button left on its first view, as after power-on)
        for _ in range(2):
            if mode() != m:
                tap(b)
    seen = []
    for b in ("NOTE", "NOTE", "NOTE", "DRUM", "DRUM", "PERFORM", "PERFORM", "DRUM", "DRUM", "PERFORM", "PERFORM"):
        tap(b); seen.append(MODES.get(mode(), "?"))
    print("  modes:", " -> ".join(seen))
    want = ["NOTE", "CHORD", "NOTE", "DRUM", "UNIVERSAL", "PERFORM", "FADERS", "UNIVERSAL", "DRUM", "FADERS", "PERFORM"]
    check(seen == want, "v0.51 second views, each reopened as left: NOTE / CHORD, DRUM / UNIVERSAL, PERFORM mode / FADERS")
    tap("NOTE"); tap("PATSONG"); s1 = (mode(), byte(S["song_edit"]))
    if not byte(S["bar_msgs"]) and not word("dawm_seen"):
        tap("PATSONG"); check(s1 == (0, 1) and mode() == 1 and not byte(S["song_edit"]), "v0.51 PATTERN/SONG = the song editor, again = back to NOTE (nothing connected)")
    else:
        check(s1 == (0, 1), "v0.51 PATTERN/SONG = the song editor (again would be host / DAW mode: try it by hand)")
    to_step()

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 2. v0.44 CHORD's piano sets the key (the hold-NOTE key page is gone) ----
    to_chord()
    check(mode() == 6, "NOTE twice: CHORD")
    run(f"combo SHIFT {scale_pad(1)}\nwait 150\ntap {root_pad(7)}\nwait 150")
    check(g("key_scale") == 2 and g("key_root") == 7 and g("root_hi") == 0, "SHIFT + piano pad 2 = Major; piano G = the root")
    run("tap P1.7\nwait 150")
    hi = (g("key_root"), g("root_hi"))
    run(f"tap {root_pad(7)}\nwait 150")
    check(hi == (0, 1) and g("key_root") == 7 and g("root_hi") == 0, f"the piano's high C = root C, chords an octave up ({hi}); G again clears it")
    run("press NOTE\nwait 700\nrelease NOTE\nwait 150")
    check(mode() == 1, "a long NOTE press just switches (no key page any more): CHORD -> NOTE")

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 3. NOTE mode in G major: the one fixed layout, bass strings from the root ----
    if mode() != 1:
        tap("NOTE")
    kb = g("kb_base") or 48
    if not 1 <= kb <= 96:
        kb = 48
    base = key_base(7, kb)
    if base < 0:
        base += 12
    got = notes_during("tap P3.0\ntap P2.0\ntap P3.1")
    ons = [n for on, n in got if on]
    print("  NOTE notes:", ons)
    check(mode() == 1 and ons == [base, base + 5, base + 1],
          f"v0.44 NOTE: starts on the key's root (G), rows a 4th apart, every semitone ({ons} vs {[base, base + 5, base + 1]})")
    run("combo SHIFT GRID_R\nwait 150")
    check(g("key_root") == 7, "v0.44 SHIFT + GRID no longer changes the key")
    run("combo SHIFT GRID_L\nwait 150")

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 4. v0.44 CHORD mode: triads (bottom row), slots (row 3), octave / inversion pads, keyboards (right) ----
    to_chord()
    # (the chord pads' octave / inversion are his to set: bring them to 0 here; the end of the check puts his back)
    for _ in range(8):
        co = g("ch_oct") - 8 if g("ch_oct") else 0   # (not `o`: that is the MIDI port)
        if co == 0:
            break
        tap("P0.0" if co > 0 else "P0.7")
    while g("ch_inv") % 4:
        tap("P0.3")
    check((g("ch_oct") in (0, 8)) and g("ch_inv") % 4 == 0, "(CHORD's octave and inversion at 0 for the chord checks)")
    cbase = key_base(7, 59)                            # the chord pads' root around C3: G3
    got = notes_during("tap P3.0")
    check(sorted(n for on, n in got if on) == [cbase, cbase + 4, cbase + 7] and sorted(n for on, n in got if not on) == [cbase, cbase + 4, cbase + 7],
          f"triad pad 1 = G major ({cbase} +4 +7), all three end on release")
    got = notes_during("tap P3.7")
    check(sorted(n for on, n in got if on) == [cbase + 12, cbase + 16, cbase + 19], "triad pad 8 = chord I an octave up")
    got = notes_during("press P3.0\nwait 100\npress P3.4\nwait 100\nrelease P3.0\nwait 150\nrelease P3.4")
    offs_mid = [n for on, n in got[6:8]] if len(got) >= 8 else []
    v = [cbase + 7, cbase + 11, cbase + 14]          # degree 5 of G major = D F# A
    print("  overlap I + V:", got)
    check(sorted(n for on, n in got[:6] if on) == sorted([cbase, cbase + 4, cbase + 7] + v), "I and V held together: 6 note-ons")
    check(sorted(offs_mid) == [cbase, cbase + 4], "letting go of I ends G and B only: D is still held by V")
    check(sorted(n for on, n in got[8:] if not on) == sorted(v), "letting go of V ends D, F#, A")
    run("tap P0.7\nwait 150")
    got = notes_during("tap P3.0")
    run("tap P0.0\nwait 150")
    check(sorted(n for on, n in got if on) == [cbase + 12, cbase + 16, cbase + 19] and g("ch_oct") in (0, 8),
          f"the top-right pad: chord pads an octave up ({got}); top-left: back")
    run("tap P0.3\nwait 150")
    got = notes_during("tap P3.0")
    run("tap P0.3\nwait 100\ntap P0.3\nwait 100\ntap P0.3\nwait 150")
    check(sorted(n for on, n in got if on) == [cbase + 4, cbase + 7, cbase + 12] and g("ch_inv") == 0,
          f"the inversion pad: 1st inversion (B D G), 4 taps = back to root position ({got})")
    # v0.48 four one-row keyboards: keyboard 1 = the top row, the scale's degrees from G in its octave (default C5)
    ko = (g("crow_oct", 0) - 1) if g("crow_oct", 0) else 5
    kr = key_base(7, 12 * (ko + 1) + 11)
    major = [0, 2, 4, 5, 7, 9, 11, 12]
    got = notes_during("tap P0.8\ntap P0.12\ntap P0.15")
    check([n for on, n in got if on] == [kr, kr + major[4], kr + 12],
          f"v0.48 keyboard 1 (top row) = G major from G: pads 1, 5, 8 ({got}, root {kr})")
    k4o = (g("crow_oct", 3) - 1) if g("crow_oct", 3) else 2
    k4 = key_base(7, 12 * (k4o + 1) + 11)
    got = notes_during("tap P3.8")
    check([n for on, n in got if on] == [k4], f"v0.48 keyboard 4 (bottom row) pad 1 = G in its own octave ({got}, root {k4})")
    # v0.48 ALT + tap picks (nothing plays) and it stays picked after ALT is let go: SELECT = its channel, GRID = its
    # octave; a push on SELECT = done
    kt = g("kb_track") % 8
    t3 = (g("crow_trk", 2) - 1) % 8 if g("crow_trk", 2) else (kt + 3) % 8
    c3 = g("m_chan", t3) or t3 + 1
    o3 = g("crow_oct", 2)
    got = notes_during("press ALT\nwait 100\ntap P2.9\nwait 100\nrelease ALT\nwait 100\nturn SELECT +1\nwait 100\ntap GRID_R\nwait 150")
    c3b, o3b, pk, po = g("m_chan", t3), g("crow_oct", 2), word("cpick"), byte(S["pick_on"])
    run("turn SELECT -1\nwait 100\ntap GRID_L\nwait 100\ntap SELECT\nwait 150")
    po2 = byte(S["pick_on"])
    check(po == 1 and po2 == 0, f"v0.48 the pick stays after ALT is let go ({po}); a push on SELECT ends it ({po2})")
    check(not [n for on, n in got if on] and pk == 3 and c3b == c3 % 16 + 1 and o3b == ((o3 - 1) if o3 else 3) + 2
          and (g("m_chan", t3) or t3 + 1) == c3 and (g("crow_oct", 2) - 1 if g("crow_oct", 2) else 3) == ((o3 - 1) if o3 else 3),
          f"v0.48 ALT + tap keyboard 3: picked ({pk}), nothing played ({got}); then SELECT = its channel ({c3} -> {c3b}), GRID = its octave ({o3} -> {o3b}); both back")
    ck = g("m_chan", kt) or kt + 1
    run("press ALT\nwait 100\ntap P3.1\nwait 100\nturn SELECT +1\nwait 150")
    ckb, pk = g("m_chan", kt), word("cpick")
    run("turn SELECT -1\nwait 100\nrelease ALT\nwait 100\ntap SELECT\nwait 150")
    check(pk == 0 and ckb == ck % 16 + 1 and (g("m_chan", kt) or kt + 1) == ck,
          f"v0.48 ALT + tap a chord pad: the chords picked ({pk}); ALT + SELECT = NOTE's track's channel ({ck} -> {ckb} -> back)")
    # an empty slot (row 3): hold it, play G B D F# on the top keyboard = Gmaj7
    run(f"press P2.{SL}\nwait 100\ntap P0.8\ntap P0.10\ntap P0.12\ntap P0.14\nwait 100\nrelease P2.{SL}\nwait 200")
    c4 = g("cslot4", SL)
    check([g("cslot", 3 * SL + k) for k in range(3)] == [kr + 1, 4, 7] and c4 == 11, f"v0.43 hold slot 1 + play G B D F#: saved as root G +4 +7 +11 ({c4})")
    got = notes_during(f"tap P2.{SL}")
    check(sorted(n for on, n in got if on) == [kr, kr + 4, kr + 7, kr + 11], "tap slot 1: plays Gmaj7 (4 notes)")
    run(f"combo SHIFT P2.{SL}\nwait 200")
    check([g("cslot", 3 * SL + k) for k in range(3)] == [0, 0, 0] and g("cslot4", SL) == 0, "SHIFT + slot 1: cleared (all 4 notes)")
    shown = byte(S["status_line"]); time.sleep(2.4); left = byte(S["status_line"])
    check(shown == ord("s") and left == 0, f"'slot 1 cleared' shows, then goes by itself ({shown}, {left})")
    mutes_before = [mute_bit(t) for t in range(32)]
    tap("ROW2")
    check([mute_bit(t) for t in range(32)] == mutes_before, "CHORD: a row button mutes nothing")

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 5. NOTE / DRUM rows mute nothing any more ----
    tap("NOTE"); tap("ROW2")
    check([mute_bit(t) for t in range(32)] == mutes_before, "NOTE: a row button mutes nothing")
    tap("DRUM"); tap("ROW3")
    check([mute_bit(t) for t in range(32)] == mutes_before, "DRUM: rows 2-4 mute nothing")

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 6. MUTE mode (v0.41 layout: tracks left, rows of 8 from the bottom; patterns right) ----
    to_perform()
    check(mode() == 7, "v0.51 PERFORM: the tracks + launcher page")
    t0, t1 = mute_bit(0), mute_bit(1)
    tap("P3.0")
    check(mute_bit(0) != t0, "tap T1's pad (bottom left): its mute flips")
    tap("P3.0")
    check(mute_bit(0) == t0, "tap again: back")
    run("combo SHIFT P3.0\nwait 150")
    check(word("solo_v") == 1, "SHIFT + T1: solo T1 (only)")
    f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
    f.write("press P3.1\nwait 700\nrelease P3.1\nwait 150\n"); f.close()
    pr = subprocess.Popen([sys.executable, "-B", PRESS, "script", f.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.4); held = word("mom_v"); pr.wait(); os.unlink(f.name)
    check(held == 2 and word("mom_v") == 0 and word("solo_v") == 1, f"solo on: holding T2 = heard while held (mom_v {held}), let go = back out, solo unchanged")
    run("combo SHIFT P3.1\nwait 150")
    check(word("solo_v") == 3, "SHIFT + T2 during the solo: added (T1 + T2)")
    tap("P3.1")
    check(word("solo_v") == 1, "tap a soloed track (T2): it leaves the solo")
    run("combo SHIFT P3.1\nwait 150\ncombo SHIFT P3.0\nwait 150")
    check(word("solo_v") == 0 and mute_bit(0) == t0 and mute_bit(1) == t1, "SHIFT + a soloed track: the solo ends, mutes as they were")
    # mute all / unmute all, and back
    m0 = [mute_bit(t) for t in range(32)]
    tap("ROW2")
    m1 = [mute_bit(t) for t in range(32)]
    tap("ROW2")
    check(all(m1) and [mute_bit(t) for t in range(32)] == m0, "v0.43 row 2 = mute all; again = the mutes back")
    run("combo SHIFT P3.0\nwait 150")            # a solo on, then clear
    tap("ROW1")
    m2 = [mute_bit(t) for t in range(32)]; s2 = word("solo_v")
    tap("ROW1")
    check(not any(m2) and s2 == 0 and [mute_bit(t) for t in range(32)] == m0 and word("solo_v") == 1,
          "v0.43 row 1 = clear (every mute off, the solo ended); again = the mutes AND the solo back")
    run("combo SHIFT P3.0\nwait 150")
    check(word("solo_v") == 0, "(the solo ended again)")
    # choke group editing
    run("combo ALT P3.0\nwait 100\ncombo ALT P3.1\nwait 150")
    check(g("mgrp", 0) == 0x11, f"ALT + T1, ALT + T2: both in choke group 1 ({g('mgrp', 0):#x})")
    run("press ALT\nwait 100\nturn SELECT +1\nwait 150\nrelease ALT\nwait 100")
    cg = word("cg_cur")
    run("press ALT\nwait 100\nturn SELECT -1\nwait 150\nrelease ALT\nwait 100")
    check(cg == 2 and word("cg_cur") == 1, f"ALT + SELECT: the next choke group ({cg}), and back")
    run("combo ALT P3.0\nwait 100\ncombo ALT P3.1\nwait 150")
    check(g("mgrp", 0) == 0, "ALT + T1, ALT + T2 again: out of the group")
    # the launcher, the chain, and the choke on the wire (in an EMPTY pattern; his own patterns are not touched)
    def pat_size(pp):
        h = lambda a: byte(a) | byte(a + 1) << 8
        return h(S["off"] + 2 * (pp + 1) * 32) - h(S["off"] + 2 * pp * 32)
    cp = g("cur_pat")
    pe = next((x for x in range(31, -1, -1) if x != cp and pat_size(x) == 0), None)
    if pe is None:
        check(False, "no empty pattern to test the launcher / choke in")
    else:
        pad = lambda x: f"P{3 - x // 8}.{8 + x % 8}"
        run(f"press PATSONG\nwait 100\ntap {pad(cp)}\nwait 100\ntap {pad(pe)}\nwait 100\nrelease PATSONG\nwait 150")   # v0.45: hold PATTERN/SONG = chain
        check(mode() == 7, "letting PATTERN/SONG go after a chain stays on the launcher (no song editor)")
        check(word("chain_n") == 2 and g("cur_pat") == cp, f"v0.45 hold PATTERN/SONG + pattern {cp + 1}, {pe + 1}: a chain of 2 (stopped: the first plays)")
        tap(pad(cp))
        check(word("chain_n") == 0 and g("cur_pat") == cp, "a plain tap: the chain ends, that pattern")
        run(f"combo ALT {pad(pe)}\nwait 150")
        check(g("cur_pat") == pe, f"ALT + pattern {pe + 1}: at once")
        DEFN = [int(x) for x in re.search(r"DEF_NOTE\[DTRACKS\] = \{([^}]*)\}", src).group(1).split(",")]
        nc = lambda t: (g("note", t) or DEFN[t], g("chan", t) or 10)
        ta, tb = next(((a, b) for a in range(4) for b in range(a + 1, 4) if nc(a) != nc(b)), (0, 1))
        print(f"  wire test tracks: T{ta + 1} {nc(ta)}, T{tb + 1} {nc(tb)} (note, channel)")
        def grp(t):
            return g("mgrp", t >> 1) >> (4 * (t & 1)) & 15
        unm = [t for t in (ta, tb) if mute_bit(t)]
        for t in unm:
            tap(f"P3.{t}")                            # (the two must play for the wire test; put back below)
        run(f"combo ALT P3.{ta}\nwait 100\ncombo ALT P3.{tb}\nwait 150") if grp(ta) != 1 or grp(tb) != 1 else None
        to_step()
        vt_was = word("view_top")                 # v0.47: the view can start on a bank's bookmark (T5 ...): to the top, back below
        if vt_was: run(f"turn SELECT -{vt_was}\nwait 150")
        vt = word("view_top")
        if vt != 0 or grp(ta) != 1 or grp(tb) != 1:
            check(False, f"view_top {vt}, groups {grp(ta)} / {grp(tb)}: the choke wire test needs the top rows and group 1")
        else:
            tap(f"P{ta}.0"); tap(f"P{tb}.0")          # both on step 1 of the empty pattern
            def capture():
                for _ in i.iter_pending():
                    pass
                ev = []
                # (PLAY pressed in the background: messages must be read AS they arrive, or they all get one timestamp)
                pf = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
                pf.write("tap PLAY\nwait 50\n"); pf.close()
                pp = subprocess.Popen([sys.executable, "-B", PRESS, "script", pf.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                t_end = time.time() + 1.5
                while time.time() < t_end:
                    for m in i.iter_pending():
                        if m.type in ("note_on", "note_off"):
                            ev.append((time.time(), m.type == "note_on" and m.velocity > 0, m.note))
                    time.sleep(0.0005)
                pp.wait(); os.unlink(pf.name)
                run("tap STOP\nwait 200")
                ons = [e for e in ev if e[1]][:2]
                print("   captured:", [(round((e[0] - ev[0][0]) * 1000, 1), "on" if e[1] else "off", e[2]) for e in ev[:8]])
                if len(ons) < 2:
                    return None
                first = ons[0]
                off = next((e for e in ev if not e[1] and e[2] == first[2] and e[0] >= first[0]), None)
                return None if off is None else (off[0] - ons[1][0]) * 1000
            choked = capture()
            to_perform(); run(f"combo ALT P3.{ta}\nwait 100\ncombo ALT P3.{tb}\nwait 150")
            to_step()
            free = capture()
            print(f"  T1's note-off after T2's hit: grouped {choked} ms, ungrouped {free} ms")
            check(choked is not None and free is not None and choked < 8 and free > 30,
                  "choke on the wire: grouped, T2's hit ends T1's note at once; ungrouped, T1 keeps its gate")
            tap(f"P{ta}.0"); tap(f"P{tb}.0")          # the two test steps gone
            check(pat_size(pe) == 0 and grp(ta) == 0 and grp(tb) == 0, "the test pattern empty again, the two tracks in no group")
        to_perform()
        for t in unm:
            tap(f"P3.{t}")
        run(f"combo ALT {pad(cp)}\nwait 150")
        check(g("cur_pat") == cp, f"back on pattern {cp + 1}")
    # timing: the next bar, while playing
    if mode() != 7:
        to_perform()
    tm0 = g("mute_timing")
    while g("mute_timing") != 2:
        tap("ROW4")
    run("tap PLAY\nwait 300\ntap P3.0\nwait 30")
    queued = word("pend_flip") & 1 and mute_bit(0) == t0
    t_end = time.time() + 6
    while time.time() < t_end and mute_bit(0) == t0:
        time.sleep(0.1)
    check(queued and mute_bit(0) != t0, "timing 'bar', playing: the mute waits (queued), then lands on the bar")
    tap("P3.0")
    t_end = time.time() + 6
    while time.time() < t_end and mute_bit(0) != t0:
        time.sleep(0.1)
    run("tap STOP\nwait 200")
    while g("mute_timing") != tm0:
        tap("ROW4")
    check(mute_bit(0) == t0 and g("mute_timing") == tm0, "T1 and the timing put back")

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    if vt_was:
        to_step(); run(f"turn SELECT +{vt_was}\nwait 150")
    # ---- 7. STEP: SHIFT + row button = solo ----
    to_step()
    run("combo SHIFT ROW1\nwait 150")
    s1 = word("solo_v")
    run("combo SHIFT ROW1\nwait 150")
    check(s1 and bin(s1).count("1") == 1 and word("solo_v") == 0, "STEP: SHIFT + row 1 = solo its track; again = off")

    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 8. v0.40f STEP: hold a row button + ALT = clear that track (ALT blinks meanwhile); SHIFT + REC undoes it ----
    if "row_clear_ok" in src:
        def half(a):                                  # a uint16 at address a (the off[] table need not start on a word)
            return byte(a) | byte(a + 1) << 8
        def blk_size(pp, tt):
            k = pp * 32 + tt
            return half(S["off"] + 2 * (k + 1)) - half(S["off"] + 2 * k)
        def alt_led():
            return byte(S["led_level"] + 207)       # LED_ALT_Y
        to_step()
        idle = {alt_led() for _ in range(6) if time.sleep(0.1) is None}
        # (fire_press lets go of everything when its script ends: the hold, the reading and the ALT share ONE script)
        vt = word("view_top")
        t = vt if vt < 16 else vt + 8 if vt < 24 else vt - 8   # vtrack(view_top): row 1's track
        pt = g("cur_pat")
        mutes0 = [mute_bit(x) for x in range(32)]
        added = blk_size(pt, t) == 0
        if added:
            tap("P0.0")                               # (the track had no steps in this pattern: give it one)
        size0 = blk_size(pt, t)
        f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
        f.write("press ROW1\nwait 1400\ntap ALT\nwait 150\nrelease ROW1\nwait 200\n"); f.close()
        pr = subprocess.Popen([sys.executable, "-B", PRESS, "script", f.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.5)
        held_t = word("held_row_t") if word("held_row") == 0 else -1
        seen = {alt_led() for _ in range(8) if time.sleep(0.09) is None}
        pr.wait(); os.unlink(f.name)
        check(len(idle) == 1 and len(seen) == 2 and held_t == t, f"ALT steady while nothing is held ({idle}), blinks while row 1 is held ({seen}, track {held_t})")
        msg = bytes(byte(S["status_line"] + k) for k in range(12)).split(b"\0")[0].decode(errors="replace")
        check(size0 > 0 and blk_size(pt, t) == 0 and msg.endswith(" cleared"),
              f"row 1 held + ALT: track {t} in pattern {pt + 1} cleared ({size0} -> {blk_size(pt, t)} bytes, '{msg}')")
        check([mute_bit(x) for x in range(32)] == mutes0, "letting row 1 go after ALT mutes nothing")
        run("combo SHIFT REC\nwait 200")
        check(blk_size(pt, t) == size0, f"SHIFT + REC: the steps come back ({blk_size(pt, t)} bytes)")
        if added:
            tap("P0.0")                               # the step this check added: gone again
            check(blk_size(pt, t) == 0, "the step this check added is gone again")
    print("  (loop max so far: %d us)" % word("loop_max_us"))
    # ---- 9. v0.45: tap tempo (v0.48 SHIFT + DRUM only), accent mode, SELECT = channel, song mode back, 8 drum groups, the triad row ----
    to_step()
    bpm0 = g("bpm") | g("bpm", 1) << 8
    for _ in range(3):                              # (DRUM reopens the view left last: the groups, not UNIVERSAL)
        if mode() != 2:
            tap("DRUM")
    run("wait 300\nloop 4\ntap DRUM 60\nwait 440\nend\nwait 300")
    bpm_plain, m_plain = g("bpm") | g("bpm", 1) << 8, mode()
    check(bpm_plain == bpm0 and m_plain == 2, f"v0.51 DRUM again x4 = UNIVERSAL and back, twice (on DRUM; no tap tempo, tempo {bpm0} -> {bpm_plain})")
    run("press SHIFT\nwait 100\nloop 5\ntap DRUM 60\nwait 440\nend\nrelease SHIFT\nwait 300")
    bpm1 = g("bpm") | g("bpm", 1) << 8
    d = bpm0 - bpm1
    if d:
        run(f"press SHIFT\nwait 100\nturn SELECT {'+' if d > 0 else ''}{d}\nwait 200\nrelease SHIFT\nwait 150")
    check(110 <= bpm1 <= 130 and (g("bpm") | g("bpm", 1) << 8) == bpm0, f"v0.48 SHIFT + DRUM x5, 500 ms apart = tap tempo ({bpm0} -> {bpm1}), put back")
    # v0.48 DRUM: ALT + tap a group, ALT + SELECT = its channel
    gc0 = g("grid_chan", 1)
    run("press ALT\nwait 100\ntap P0.4\nwait 100\nrelease ALT\nwait 100\nturn SELECT +1\nwait 150")
    gc1, gs = g("grid_chan", 1), word("grid_sel")
    run("turn SELECT -1\nwait 100\ntap SELECT\nwait 150")
    check(gs == 1 and (gc1 or 1) == (gc0 or 1) % 16 + 1 and g("grid_chan", 1) == (gc0 or 1) and byte(S["pick_on"]) == 0,
          f"v0.48 DRUM: ALT + tap group 2, let go, SELECT = its channel ({gc0} -> {gc1} -> back), push = done ({byte(S['pick_on'])})")
    # 8 groups: GRID right = groups 5-8 (group 5's pad 1 on its own channel)
    gb = g("grid_base2", 0) or 36
    gc = g("grid_chan2", 0) or 4
    run("tap GRID_R\nwait 150")
    got = []
    for _ in i.iter_pending():
        pass
    run("tap P3.0\nwait 150"); time.sleep(0.1)
    got = [(m.channel + 1, m.note) for m in i.iter_pending() if m.type == "note_on" and m.velocity]
    dp = word("dpage")
    run("tap GRID_L\nwait 150")
    check(dp == 1 and got == [(gc, gb)] and word("dpage") == 0, f"v0.45 DRUM GRID right = groups 5-8: pad 1 = group 5 ({got} vs ch {gc} note {gb}); GRID left = back")
    # accent mode
    run("combo SHIFT STEP\nwait 150")
    acc = byte(S["accent_on"])
    for _ in i.iter_pending():
        pass
    run("tap P3.0\nwait 150"); time.sleep(0.1)
    vel = [m.velocity for m in i.iter_pending() if m.type == "note_on" and m.velocity]
    run("combo SHIFT STEP\nwait 150")
    check(acc == 1 and vel == [127] and byte(S["accent_on"]) == 0, f"v0.45 SHIFT + STEP = accent mode: a drum pad plays 127 ({vel}); again = off")
    # NOTE: ALT + SELECT = the channel of NOTE's track (v0.49b: SELECT alone = which track)
    tap("NOTE")
    kt = g("kb_track") % 8
    c0 = g("m_chan", kt)
    run("press ALT\nwait 100\nturn SELECT +1\nwait 150\nrelease ALT\nwait 100")
    c1 = g("m_chan", kt)
    run("press ALT\nwait 100\nturn SELECT -1\nwait 150\nrelease ALT\nwait 100")
    check(g("kb_track") % 8 == kt and (c1 or kt + 1) == (c0 or kt + 1) % 16 + 1 and g("m_chan", kt) == ((c0 or kt + 1)),
          f"v0.49b NOTE: ALT + SELECT = the channel of NOTE's track ({c0} -> {c1} -> back), the track unchanged")
    # song mode: PATTERN/SONG = the song editor; SHIFT + PATTERN/SONG = song mode on / off
    so, cp0 = g("song_on"), g("cur_pat")
    to_step(); tap("PATSONG")
    se = byte(S["song_edit"])
    sc0 = g("song_cur")
    run("tap P3.9\nwait 150")
    sc1 = g("song_cur")
    run(f"tap P3.{8 + sc0 % 8}\nwait 150")
    check(sc1 == 1 and g("song_cur") == sc0, f"v0.46 the song editor's pad 10 = song 2 ({sc1}), back to song {sc0 + 1}")
    run("combo SHIFT PATSONG\nwait 150")
    s1 = g("song_on")
    run("combo SHIFT PATSONG\nwait 150")
    check(se == 1 and mode() == 0 and s1 == (0 if so else 1) and g("song_on") == so, f"v0.51 PATTERN/SONG = the song editor ({se}); SHIFT + it = song mode on / off ({so} -> {s1} -> back)")
    to_step()
    if g("cur_pat") != cp0:                         # (song mode on, stopped, goes to the song's first pattern: back to his)
        first = g("cur_pat"); to_perform()
        run(f"combo ALT P{3 - cp0 // 8}.{8 + cp0 % 8}\nwait 200"); to_step()
        check(g("cur_pat") == cp0, f"the song took pattern {first + 1}; back on pattern {cp0 + 1}")
    # the triad row in a 5-note scale (Hirajoshi, scale 16): pads 1-5 its chords, pad 6 = I up, pads 7-8 dark
    to_chord()
    sc0 = g("key_scale")
    run(f"combo SHIFT {scale_pad(15)}\nwait 150")
    got6 = notes_during("tap P3.5"); got1 = notes_during("tap P3.0"); got8 = notes_during("tap P3.7")
    run(f"combo SHIFT {scale_pad((sc0 - 1) if sc0 else 1)}\nwait 150")
    on6 = sorted(n for on, n in got6 if on); on1 = sorted(n for on, n in got1 if on)
    check(g("key_scale") == (sc0 or 2) and on1 and on6 == [n + 12 for n in on1] and not [n for on, n in got8 if on],
          f"v0.45 5-note scale: pad 6 = chord I an octave up ({on6} vs {on1}), pad 8 dark ({got8})")
    to_step()

    # ---- 10. v0.47: hold STEP + SELECT (turn = 4 tracks a click, push = jump T1 <-> M1); a plain STEP tap still flips ----
    to_step()
    vt0 = word("view_top")
    run("press STEP\nwait 100\nturn SELECT +1\nwait 150\nrelease STEP\nwait 150")
    vt1 = word("view_top")
    check(vt1 == min(vt0 + 4, 28) and mode() == 0 and not byte(S["trkvol"]),
          f"v0.47 hold STEP + SELECT one click: 4 tracks down ({vt0} -> {vt1}), no fader flip on release")
    run("press STEP\nwait 100\nturn SELECT -1\nwait 150\nrelease STEP\nwait 150")
    check(word("view_top") == max(vt1 - 4, 0), f"v0.47 and one click back ({word('view_top')})")
    run("press STEP\nwait 100\ntap SELECT\nwait 150\nrelease STEP\nwait 150")
    j1 = word("view_top")
    run("press STEP\nwait 100\ntap SELECT\nwait 150\nrelease STEP\nwait 150")
    j2 = word("view_top")
    check({j1, j2} == {0, 24} and not byte(S["trkvol"]), f"v0.47 hold STEP + push SELECT: jumps T1 <-> M1 ({vt0} -> {j1} -> {j2})")
    tap("STEP"); f1 = byte(S["trkvol"])
    tap("STEP"); f2 = byte(S["trkvol"])
    check(f1 and not f2, "v0.47 a plain STEP tap still flips the track volume faders, and back (now on release)")
    if word("view_top") != vt0: run("turn SELECT " + ("+" if vt0 > word("view_top") else "-") + str(abs(vt0 - word("view_top"))) + "\nwait 150")
    check(word("view_top") == vt0, f"the track view put back ({vt0})")
    # v0.47 STEP's knob banks = track bookmarks: KNOB MODE goes to each bank's place; 4 taps = back where it was
    kb0, bv = g("knob_bank"), [g("bank_view", k) for k in range(4)]
    want = lambda b: (bv[b] - 1) if bv[b] else [0, 4, 24, 28][b]
    seen = []
    for n in range(1, 5):
        run("tap KNOBMODE\nwait 200")
        seen.append((g("knob_bank"), word("view_top")))
    check(all(vtp == want(b) for b, vtp in seen) and seen[-1][0] == kb0 and [g("bank_view", k) for k in range(4)] == bv,
          f"v0.47 KNOB MODE in STEP: each bank shows its own tracks {seen}, bookmarks untouched, back on bank {kb0 + 1}")
    print("  (loop max so far: %d us)" % word("loop_max_us"))
finally:
    run("release_all\ntap STOP\nwait 200")
    to_step()
    # the key back, through CHORD's piano (v0.44): the scale, the root, the high C; the chord pads' octave / inversion
    to_chord()
    sc = (orig["key_scale"] - 1) if orig["key_scale"] else 1
    rt = orig["key_root"] % 12
    rp = "P1.7" if (rt == 0 and orig["root_hi"]) else root_pad(rt)
    run(f"combo SHIFT {scale_pad(sc)}\nwait 150\ntap {rp}\nwait 150")
    o_now = g("ch_oct") - 8 if g("ch_oct") else 0
    o_was = orig["ch_oct"] - 8 if orig["ch_oct"] else 0
    for _ in range(abs(o_was - o_now)):
        tap("P0.7" if o_was > o_now else "P0.0")
    while g("ch_inv") != orig["ch_inv"] % 4:
        tap("P0.3")
    to_step()
    if orig["key_scale"] == 0 and g("key_scale") == 2:
        print("  (the key was the never-set default C major; it is now set explicitly to C major: same sound)")
    check(g("key_root") == rt and (g("key_scale") or 2) == (orig["key_scale"] or 2) and g("root_hi") == orig["root_hi"]
          and g("ch_inv") == orig["ch_inv"] % 4 and (g("ch_oct") or 8) == (orig["ch_oct"] or 8) and g("note_layout") == orig["note_layout"],
          "the key, CHORD's octave / inversion / high C put back; the old layout byte untouched")
    check([mute_bit(t) for t in range(32)] == orig_mutes and word("solo_v") == 0, "every mute as it was, no solo")
    check(levels() == lv_start, "every track volume as it was")
print("ALL OK" if ok_all else "SOMETHING FAILED")
sys.exit(0 if ok_all else 1)
