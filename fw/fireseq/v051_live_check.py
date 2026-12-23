"""Live check for v0.51, run on the Pi with the Fire on it: PAINT mode over the views, both count-ins, PATTERN/SONG.
    python3 -B v051_live_check.py <the RUNNING build's .elf>             everything (run it stopped, nobody touching the Fire)
    python3 -B v051_live_check.py <the RUNNING build's .elf> --soak      Paint + STOP + PLAY only (the soak runs this each cycle)
Presses go through the Fire's own code (fire_press.py), state is read back from RAM (09 peek). Every colour it sets is put
back; pattern_snap.py before / after proves it. Lines that matter start with FAIL."""
import os, re, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
try:
    import orc1_midisafe; orc1_midisafe.install()
except Exception:
    pass
import mido
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midi_retry  # noqa: F401  (a port vanishing mid-listing)

ELF, SOAK = sys.argv[1], "--soak" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
HDR = [0x7D, 0x4F, 0x52, 0x43]
bad = n = 0


def check(cond, label):
    global bad, n
    n += 1; bad += not cond
    if not cond or not SOAK:
        print(("  ok   " if cond else "  FAIL ") + label, flush=True)


src = open(os.path.join(HERE, "main.c"), encoding="utf-8").read()
end = src.index("} global_t;"); start = src.rindex("typedef struct", 0, end)
defs = "\n".join(l for l in src.splitlines() if re.match(r"#define [A-Z_0-9]+ +[\w() +*-]+\s*(/\*.*)?$", l))
fields = ["trk_col", "ui_col", "pat_col", "fad_col", "fad_n", "uni_page"]
c = ("#include <stdio.h>\n#include <stdint.h>\n#include <stdbool.h>\n#include <stddef.h>\n#define CH_SLOTS 8\n" + defs + "\n" + src[start:end]
     + "} global_t;\nint main(void){" + "".join(f'printf("{f} %zu\\n", offsetof(global_t, {f}));' for f in fields) + 'printf("size %zu\\n", sizeof(global_t));}\n')
with tempfile.TemporaryDirectory() as d:
    open(d + "/o.c", "w").write(c)
    subprocess.run(["gcc", "-w", "-o", d + "/o", d + "/o.c"], check=True)
    OFF = {k: int(v) for k, v in (l.split() for l in subprocess.run([d + "/o"], capture_output=True, text=True).stdout.splitlines())}
S, SZ = {}, {}
for l in subprocess.run(["arm-none-eabi-nm", "-S", ELF], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 4:
        S.setdefault(p[3], int(p[0], 16)); SZ.setdefault(p[3], int(p[1], 16))
if SZ.get("G") != OFF["size"]:
    sys.exit(f"FAIL global_t: source {OFF['size']}, ELF {SZ.get('G')}: not this build's tree")
need = ["mode", "song_edit", "trkvol", "paintm", "pm_view", "playing", "rec_arm", "count_n", "hostm", "menu_on", "menu_sel", "menu_grp", "paint_cur", "perf_last", "note_last", "drum_last", "dpage", "fad_top", "view_top"]
if [k for k in need if k not in S]:
    sys.exit("FAIL no symbol " + " ".join(k for k in need if k not in S))
o = mido.open_output(next(x for x in mido.get_output_names() if "FLAME seq" in x))
i = mido.open_input(next(x for x in mido.get_input_names() if "FLAME seq" in x))


def peek(a):
    for _ in range(4):
        for _ in i.iter_pending(): pass
        o.send(mido.Message("sysex", data=HDR + [9] + [(a >> (7 * k)) & 0x7F for k in range(5)]))
        t = time.time() + 0.5
        while time.time() < t:
            for m in i.iter_pending():
                if m.type == "sysex" and list(m.data[:10]) == HDR + [9] + [(a >> (7 * k)) & 0x7F for k in range(5)]:   # (another tool may be asking too)
                    return sum((m.data[10 + k] & 0x7F) << (7 * k) for k in range(5)) & 0xFFFFFFFF
            time.sleep(0.002)
    sys.exit("FAIL no 09 reply")


def byte(a): return (peek(a & ~3) >> (8 * (a & 3))) & 0xFF
def v(name): return byte(S[name])
def g(field, k=0): return byte(S["G"] + OFF[field] + k)


PRESS = os.path.join(HERE, "fire_press.py")
def press(*a, wait=0.15):
    r = subprocess.run([sys.executable, "-B", PRESS] + [str(x) for x in a], capture_output=True, text=True)
    if r.returncode: check(False, f"press {a}: {(r.stderr or r.stdout).strip()[-200:]}")
    time.sleep(wait)


def at(): return v("mode"), v("song_edit"), v("trkvol")
STEP, NOTE, DRUM, FADER, UNI, _, CHORD, MUTE = range(8)

# ---- Paint: open it from the menu
row = [m.group(1) for m in re.finditer(r'^    \{"([^"]*)", +0,', src[src.index("MENU[] = {"):src.index("help_pages")], re.M)].index("Paint")
where = at()
press("tap", "BROWSER")
for _ in range(20):                                     # (the menu moves one row per turn, however far it was)
    d = row - v("menu_sel")
    if not d: break
    press("turn", "SELECT", "+1" if d > 0 else "-1", wait=0.05)
check(v("menu_on") == 1 and v("menu_grp") == 0 and v("menu_sel") == row, "BROWSER, the Paint row")
press("tap", "SELECT")
check(v("paintm") == 1 and v("pm_view") == 0, "Paint opens on the free drawing")
if v("paintm") != 1: sys.exit("FAIL Paint did not open: stopping here")


def pick(col): press("combo", "SHIFT", f"P{col // 8 * 2}.{col % 8 * 2}", wait=0.1)


def paint_one(label, pad, field, k, col=8):
    was = g(field, k)
    if was == col + 1: col = 3
    pick(col); check(v("paint_cur") == col, f"{label}: SHIFT + a block picks colour {col}")
    press("tap", pad); check(g(field, k) == col + 1, f"{label}: a tap colours it")
    press("tap", pad); check(g(field, k) == 0, f"{label}: the same again = its default")
    if was: pick(was - 1); press("tap", pad)
    check(g(field, k) == was, f"{label}: put back ({was})")


press("tap", "NOTE"); check(v("mode") == NOTE and v("pm_view") == 1, "NOTE = the keyboard")
paint_one("the root", "P3.0", "ui_col", 0)              # bottom left = the key's root (kb_base permitting)
press("tap", "NOTE"); check(v("mode") == CHORD, "NOTE again = CHORD")
paint_one("CHORD's piano", "P1.2", "ui_col", 5); paint_one("CHORD's slots", "P2.1", "ui_col", 6); paint_one("CHORD's octave pads", "P0.0", "ui_col", 3)
press("tap", "DRUM"); check(v("mode") == DRUM, "DRUM = the groups")
paint_one("a drum group", "P3.5", "ui_col", 10 + 4 * v("dpage") + 1)
press("tap", "DRUM"); check(v("mode") == UNI, "DRUM again = UNIVERSAL"); press("tap", "DRUM")
press("tap", "PERFORM"); check(v("mode") == MUTE, "PERFORM = tracks + patterns")
paint_one("pattern 1", "P3.8", "pat_col", 0); paint_one("track T1", "P3.0", "trk_col", 0)
press("tap", "PERFORM"); check(v("mode") == FADER, "PERFORM again = FADERS"); press("tap", "PERFORM")
press("tap", "STEP"); check(at() == (STEP, 0, 0), "STEP = the steps")
press("tap", "PATSONG"); check(v("pm_view") == 0 and v("paintm") == 1 and not v("hostm"), "PATTERN/SONG = the free drawing")
press("tap", "NOTE"); press("combo", "SHIFT", "BROWSER", wait=0.3)
check(not v("paintm") and not v("pm_view") and at() == (where if not where[1] else at()), f"SHIFT + BROWSER = out, back to {where}")

# ---- the count-ins
def count_in(btn, rec):
    if v("playing"): press("tap", "STOP")
    press("combo", btn, "PLAY", wait=0)
    a = v("count_n"), v("playing"), v("rec_arm")
    t = time.time() + 9
    while time.time() < t and not v("playing"): time.sleep(0.02)
    check(a[0] in (1, 2, 3, 4) and not a[1] and a[2] == rec, f"{btn} + PLAY: counting, not playing yet, REC {'on' if rec else 'off'} {a}")
    check(v("playing") == 1 and v("count_n") == 0 and v("rec_arm") == rec, f"{btn} + PLAY: then it plays, REC {'on' if rec else 'off'}")


count_in("STOP", 0)
if not SOAK:
    count_in("REC", 1); press("tap", "STOP"); press("tap", "REC"); check(v("rec_arm") == 0 and v("playing") == 0, "stopped, REC off again")
    # ---- PATTERN/SONG: the song editor, host mode, back (the brain runs on this Pi, so the 2nd press = host mode)
    for btn, m in (("NOTE", (NOTE, CHORD)), ("DRUM", (DRUM, UNI)), ("PERFORM", (MUTE, FADER)), ("STEP", (STEP,))):
        press("tap", btn, wait=0.6); w = at(); check(w[0] in m, f"{btn} opens its view {w}")
        press("tap", "PATSONG", wait=0.6); check(at() == (STEP, 1, 0), "PATTERN/SONG = the song editor")
        press("tap", "PATSONG", wait=7); h = v("hostm"); check(h == 1, "again = host mode, still on after 7 s (the ORC answered)")
        press("tap", "PATSONG", wait=0.6); check(v("hostm") == 0 and at() == w, f"again = back to {w}")
print(("ALL OK " if not bad else f"FAIL {bad} of ") + f"{n} checks" + (" (paint + count-in)" if SOAK else ""))
sys.exit(bad != 0)
