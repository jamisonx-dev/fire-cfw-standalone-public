"""Live check for v0.39m MIDI IN recording (GitHub issue 3), run on the Pi with the Fire on it.
    python3 -B midiin_live_check.py <the flashed .elf>

What it does, leaving the Fire as it found it (no setting changed, no step left behind):
  1. reads the Fire's track notes / channels from RAM (09 peek) and picks test notes that ALREADY have a track:
     a drum track's own note + channel (path 1) and the NOTE keyboard track's channel (path 2), so nothing is claimed
  2. picks an EMPTY pattern, selects it (host 0D) while stopped
  3. PLAY, sends notes with REC OFF (must record nothing), REC on, sends notes (must land), REC off, STOP
  4. reads the pattern back from RAM, then SHIFT + REC (undo) and checks it is empty again, re-selects the old pattern
Path 3 (claiming an empty drum track) is NOT driven here: it would change a saved setting; it is the pads' own code."""
import os, re, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
try:
    import orc1_midisafe; orc1_midisafe.install()
except Exception:
    pass
import mido

ELF = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
PRESS = os.path.expanduser("~/fire_fw/fire_press.py")
HDR = [0x7D, 0x4F, 0x52, 0x43]
ok_all = True


def check(cond, label):
    global ok_all
    ok_all &= bool(cond)
    print(("  ok   " if cond else "  FAIL ") + label)


# ---- field offsets of global_t: compile its definition on the host (same layout: byte / halfword / word fields) ----
src = open(os.path.join(HERE, "main.c"), encoding="utf-8").read()
end = src.index("} global_t;")
start = src.rindex("typedef struct", 0, end)
defs = "\n".join(l for l in src.splitlines() if re.match(r"#define [A-Z_0-9]+ +[\w() +*-]+\s*(/\*.*)?$", l))
fields = ["note", "chan", "kb_track", "m_chan", "x_note", "x_chan", "cc_trk"]
c = ("#include <stdio.h>\n#include <stdint.h>\n#include <stdbool.h>\n#include <stddef.h>\n" + defs + "\n"
     + src[start:end] + "} global_t;\nint main(void){" + "".join(f'printf("{f} %zu\\n", offsetof(global_t, {f}));' for f in fields)
     + 'printf("size %zu\\n", sizeof(global_t));return 0;}\n')
d = tempfile.mkdtemp()
open(os.path.join(d, "o.c"), "w").write(c)
r = subprocess.run(["gcc", "-w", "-o", os.path.join(d, "o"), os.path.join(d, "o.c")], capture_output=True, text=True)
if r.returncode:
    sys.exit("offset probe did not compile:\n" + r.stderr[:2000])
OFF = {k: int(v) for k, v in (l.split() for l in subprocess.run([os.path.join(d, "o")], capture_output=True, text=True).stdout.splitlines())}

nm = subprocess.run(["arm-none-eabi-nm", ELF], capture_output=True, text=True).stdout
S = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
nm_size = subprocess.run(["arm-none-eabi-nm", "-S", ELF], capture_output=True, text=True).stdout
gsize = next(int(l.split()[1], 16) for l in nm_size.splitlines() if l.split()[-1] == "G")
if gsize != OFF["size"]:
    sys.exit(f"global_t size mismatch: host {OFF['size']} vs ELF {gsize} (layout differs: not measuring)")

o = mido.open_output(next(n for n in mido.get_output_names() if "FLAME seq" in n))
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


def gbyte(field, k=0):
    return byte(S["G"] + OFF[field] + k)


def curpat():
    return ((peek(S["G"]) >> 16) & 0xFF)          # (pat_peek.py's reading: CURPAT = byte 2 of G)


def lit(p):
    """{track index: [steps]} of pattern p (0-31) from the step maps."""
    out = {}
    for t in range(32):
        k = p * 32 + t
        if "map" in S:                                # up to v0.39m: a fixed map array
            words = [peek(S["map"] + 16 * k + 4 * w) for w in range(4)]
        else:                                         # v0.39s on: a used block starts with its 16-byte map, an empty one is 0 bytes
            o0, o1 = blk_off(k), blk_off(k + 1)
            words = [int.from_bytes(bytes(byte(S["pool"] + o0 + 4 * w + j) for j in range(4)), "little") if o1 > o0 else 0 for w in range(4)]
        st = [w * 32 + b for w in range(4) for b in range(32) if words[w] >> b & 1]
        if st:
            out[t] = st
    return out


def blk_off(k):
    """off[k]: pool offset of (pattern, track) block k"""
    return (peek(S["off"] + 2 * (k & ~1)) >> (16 * (k & 1))) & 0xFFFF


ENTRY_AT = 0 if "map" in S else 16                    # where a block's entries start (after its map from v0.39s)


def press(*a):
    subprocess.run([sys.executable, "-B", PRESS] + list(a), check=True, capture_output=True)


def host(cmd, *data):
    o.send(mido.Message("sysex", data=HDR + [cmd] + list(data)))


def name(t):
    return f"T{t + 1}" if t < 16 else f"M{t - 15}" if t < 24 else f"T{t - 7}"


# ---- 1. the test notes, from his own settings ----
note = [gbyte("note", t) or [36, 38, 42, 46, 39, 37, 41, 45, 48, 49, 51, 56, 54, 70, 75, 63][t] for t in range(16)]
chan = [gbyte("chan", t) if 1 <= gbyte("chan", t) <= 16 else 10 for t in range(16)]
cc = [gbyte("cc_trk", k) for k in range(4)]
kb = gbyte("kb_track") % 8
mch = gbyte("m_chan", kb)
mch = mch if 1 <= mch <= 16 else kb + 1
dt = next(t for t in range(16) if not (cc[t >> 3] >> (t & 7) & 1))
# the drum note must not ALSO be caught first by an earlier drum track (first match in display order wins: fine either
# way, we just expect the first one), and the melodic channel must not be a drum track's channel for the chord notes
first_drum = next(t for t in range(16) if not (cc[t >> 3] >> (t & 7) & 1) and note[t] == note[dt] and chan[t] == chan[dt])
mnotes = [60, 64, 67]
clash = [n for n in mnotes if any(note[t] == n and chan[t] == mch for t in range(16))]
print(f"drum test: note {note[dt]} ch {chan[dt]} -> expect {name(first_drum)};  melodic: ch {mch} -> expect M{kb + 1}"
      + (f"  (WARNING: {clash} are drum notes on that channel)" if clash else ""))
if clash:
    sys.exit("pick another chord: not measuring")

# ---- 2. an empty pattern, selected while stopped ----
old = curpat()
press("tap", "STOP"); time.sleep(0.3)
empty = next(p for p in range(31, -1, -1) if not lit(p))
host(0x0D, empty); time.sleep(0.3)
check(curpat() == empty, f"pattern {empty + 1} (empty) selected, was {old + 1}")


def send_notes(spec, gap=0.35):
    for ch, ns, vel in spec:
        for n in ns:
            o.send(mido.Message("note_on", channel=ch - 1, note=n, velocity=vel))
        time.sleep(0.05)
        for n in ns:
            o.send(mido.Message("note_off", channel=ch - 1, note=n, velocity=0))
        time.sleep(gap)


SPEC = [(chan[dt], [note[dt]], 127), (mch, mnotes, 100), (chan[dt], [note[dt]], 50)]
try:
    # ---- 3. REC off: nothing; REC on: lands ----
    press("tap", "PLAY"); time.sleep(0.6)
    send_notes(SPEC)
    check(not lit(empty), "REC off: incoming notes record nothing")
    press("tap", "REC"); time.sleep(0.2)
    send_notes(SPEC)
    o.send(mido.Message("note_on", channel=mch - 1, note=72, velocity=0)); time.sleep(0.2)   # a velocity-0 note-on = note-off
    press("tap", "REC"); time.sleep(0.2)
    press("tap", "STOP"); time.sleep(0.3)
    got = lit(empty)
    print("  recorded:", {name(t): [s + 1 for s in st] for t, st in got.items()})
    check(len(got.get(first_drum, [])) == 2, f"two drum hits on {name(first_drum)}")
    m = 16 + kb
    check(len(got.get(m, [])) == 1, f"the 3 notes played together = ONE step on M{kb + 1} (a chord)")
    check(set(got) <= {first_drum, m}, "nothing on any other track (no track claimed)")
    if got.get(m):
        # melodic step bytes (steps.h step_t): b, note, cond, lock, ch2, ch3
        base = blk_off(empty * 32 + m) + ENTRY_AT
        b = [byte(S["pool"] + base + k) for k in range(6)]
        print("  M step bytes:", [hex(x) for x in b])
        sgn = lambda x: x - 256 if x > 127 else x
        check(b[1] == 60 and sorted([sgn(b[4]), sgn(b[5])]) == [4, 7], "the chord is C4 + 4 + 7 (C major)")
    if got.get(first_drum) and len(got[first_drum]) == 2:
        base = blk_off(empty * 32 + first_drum) + ENTRY_AT
        dsz = int(re.search(r"#define ST_DRUM_SIZE (\d+)u", open(os.path.join(HERE, "steps.h"), encoding="utf-8").read()).group(1))
        lv = sorted(byte(S["pool"] + base + dsz * j) & 3 for j in range(2))   # (a drum entry: 3 bytes, 4 from v0.40)
        check(lv == [1, 3], f"velocity 50 -> soft, 127 -> accent (levels {lv})")
finally:
    # ---- 4. undo, back to his pattern ----
    press("tap", "STOP"); time.sleep(0.3)
    press("combo", "SHIFT", "REC"); time.sleep(0.4)
    check(not lit(empty), f"SHIFT + REC undid the take: pattern {empty + 1} empty again")
    host(0x0D, old); time.sleep(0.3)
    check(curpat() == old, f"back on pattern {old + 1}")
print("ALL OK" if ok_all else "SOMETHING FAILED")
sys.exit(0 if ok_all else 1)
