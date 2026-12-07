"""Live check for v0.49 (REC records what was played), run on the Pi with the Fire on it.
    python3 -B len_live_check.py <the flashed .elf>
Run it TWICE: once with BROWSER > Quantize on, once with it off (it reads which and checks that one).

Leaves the Fire as it found it (the take is undone, his pattern re-selected, no setting changed):
  1. picks an EMPTY pattern, PLAY, REC on, then over MIDI IN (FLAME seq) on the NOTE keyboard track's channel:
       A  note 60 held ~7.3 steps, let go with a note-off
       B  note 62 held ~2.6 steps, let go with a note-on of velocity 0
       C  64 + 67 together, 64 let go after ~1.2 steps, 67 after ~4.1 (a chord keeps its LONGEST note)
       D  a drum hit on a drum track's own note + channel (if one has both set)
  2. REC off, keeps playing and times what the Fire itself sends back (the wire)
  3. STOP, reads the steps' bytes. Either way: each melodic step's held time = how long it was held (within 0.05 step),
     the wire's note lengths = that (within 15 ms). Quantize ON: every start byte 0 and the notes start on the grid
     (a whole number of steps apart, give or take swing). Quantize OFF: the notes start as far apart as they were
     played (within 10 ms), drums included.
  4. SHIFT + REC (undo), back to his pattern"""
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


src = open(os.path.join(HERE, "main.c"), encoding="utf-8").read()
end = src.index("} global_t;")
start = src.rindex("typedef struct", 0, end)
hdrs = "".join(open(os.path.join(HERE, h), encoding="utf-8").read() + "\n" for h in ("keys.h", "steps.h"))   # (CH_SLOTS is in keys.h)
defs = "\n".join(l for l in (hdrs + src).splitlines() if re.match(r"#define [A-Z_0-9]+ +[\w() +*-]+\s*(/\*.*)?$", l))
fields = ["note", "chan", "kb_track", "m_chan", "m_mute", "mute_bits", "cc_trk", "bpm", "swing", "rec_loose"]
c = ("#include <stdio.h>\n#include <stdint.h>\n#include <stdbool.h>\n#include <stddef.h>\n" + defs + "\n"
     + src[start:end] + "} global_t;\nint main(void){" + "".join(f'printf("{f} %zu\\n", offsetof(global_t, {f}));' for f in fields)
     + 'printf("size %zu\\n", sizeof(global_t));return 0;}\n')
d = tempfile.mkdtemp()
open(os.path.join(d, "o.c"), "w").write(c)
r = subprocess.run(["gcc", "-w", "-o", os.path.join(d, "o"), os.path.join(d, "o.c")], capture_output=True, text=True)
if r.returncode:
    sys.exit("offset probe did not compile:\n" + r.stderr[:2000])
OFF = {k: int(v) for k, v in (l.split() for l in subprocess.run([os.path.join(d, "o")], capture_output=True, text=True).stdout.splitlines())}
nm = subprocess.run(["arm-none-eabi-nm", "-S", ELF], capture_output=True, text=True).stdout
S = {l.split()[-1]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) >= 3}
gsize = next(int(l.split()[1], 16) for l in nm.splitlines() if l.split()[-1] == "G")
if gsize != OFF["size"]:
    sys.exit(f"global_t size mismatch: host {OFF['size']} vs ELF {gsize}")
_sh = open(os.path.join(HERE, "steps.h"), encoding="utf-8").read()
MSZ = int(re.search(r"#define ST_MEL_SIZE (\d+)u", _sh).group(1))
DSZ = int(re.search(r"#define ST_DRUM_SIZE (\d+)u", _sh).group(1))
if (MSZ, DSZ) != (11, 5):
    sys.exit(f"steps.h says entries are {DSZ} / {MSZ} bytes: this check is for v0.49 (5 / 11)")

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
    return (peek(S["G"]) >> 16) & 0xFF


def blk_off(k):
    a = S["off"] + 2 * k                              # (byte reads: `off` need not be 4-aligned; 09 answers aligned words only)
    return byte(a) | byte(a + 1) << 8


def lit_track(p, t):
    k = p * 32 + t
    o0, o1 = blk_off(k), blk_off(k + 1)
    if o1 == o0:
        return []
    words = [int.from_bytes(bytes(byte(S["pool"] + o0 + 4 * w + j) for j in range(4)), "little") for w in range(4)]
    return [w * 32 + b for w in range(4) for b in range(32) if words[w] >> b & 1]


def lit_any(p):
    return any(lit_track(p, t) for t in range(32))


def press(*a):
    subprocess.run([sys.executable, "-B", PRESS] + list(a), check=True, capture_output=True)


def host(cmd, *data):
    o.send(mido.Message("sysex", data=HDR + [cmd] + list(data)))


bpm = gbyte("bpm") | gbyte("bpm", 1) << 8
swing = gbyte("swing")
loose = gbyte("rec_loose") != 0
step = 60.0 / (bpm * 4)                               # seconds (main.c step_us)
W = ((swing - 50) * 2) * (60000000 // (bpm * 4)) // 100 / 1e6 if swing > 50 else 0.0
note = [gbyte("note", t) for t in range(16)]
chan = [gbyte("chan", t) for t in range(16)]
# (2026-12-07: his saved mutes had the NOTE track and T1 muted, so nothing played: use tracks that are NOT muted.
#  MIDI IN lands on: a drum track with that note + channel, else the NOTE track on that channel, else the first
#  melodic track on it (main.c record_in); so pick a melodic track that is first on its channel)
kbt = gbyte("kb_track") % 8
mchs = [(lambda c: c if 1 <= c <= 16 else k + 1)(gbyte("m_chan", k)) for k in range(8)]
m_mute = gbyte("m_mute")
d_mute = gbyte("mute_bits") | gbyte("mute_bits", 1) << 8
def reaches(k):
    c = mchs[k]
    if any(note[t] in (60, 62, 64, 67) and chan[t] == c for t in range(16)):
        return False
    return k == kbt or (mchs[kbt] != c and mchs.index(c) == k)
kb = next((k for k in [kbt] + list(range(8)) if not m_mute >> k & 1 and reaches(k)), None)
if kb is None:
    sys.exit("every melodic track that MIDI IN could record into is muted: not measuring")
mch = mchs[kb]
m = 16 + kb
cc_trk = gbyte("cc_trk") | gbyte("cc_trk", 1) << 8
dt_ = next((t for t in range(16) if 1 <= chan[t] <= 16 and chan[t] != mch and 1 <= note[t] <= 127 and not cc_trk >> t & 1
            and not d_mute >> t & 1 and all(not (note[u] == note[t] and chan[u] == chan[t]) for u in range(t))), None)
print(f"tempo {bpm} BPM (step {step * 1000:.1f} ms), swing {swing}, quantize {'OFF' if loose else 'ON'}, "
      f"melodic track M{kb + 1} on channel {mch}, drum track {'T%d note %d ch %d' % (dt_ + 1, note[dt_], chan[dt_]) if dt_ is not None else 'none (no drum track has its own note + channel)'}")

old = curpat()
press("tap", "STOP"); time.sleep(0.3)
empty = next(p for p in range(31, -1, -1) if not lit_any(p))
host(0x0D, empty); time.sleep(0.3)
check(curpat() == empty, f"pattern {empty + 1} (empty) selected, was {old + 1}")
ch0 = mch - 1
held, at = {}, {}
try:
    press("tap", "PLAY"); time.sleep(0.6)
    press("tap", "REC"); time.sleep(0.2)
    o.send(mido.Message("note_on", channel=ch0, note=60, velocity=100)); t0 = at[60] = time.monotonic()
    time.sleep(7.3 * step); o.send(mido.Message("note_off", channel=ch0, note=60)); held[60] = (time.monotonic() - t0) / step
    time.sleep(2.2 * step)
    o.send(mido.Message("note_on", channel=ch0, note=62, velocity=100)); t0 = at[62] = time.monotonic()
    time.sleep(2.6 * step); o.send(mido.Message("note_on", channel=ch0, note=62, velocity=0)); held[62] = (time.monotonic() - t0) / step
    time.sleep(1.37 * step)
    if dt_ is not None:
        o.send(mido.Message("note_on", channel=chan[dt_] - 1, note=note[dt_], velocity=100)); at["D"] = time.monotonic()
        o.send(mido.Message("note_off", channel=chan[dt_] - 1, note=note[dt_]))
    time.sleep(0.83 * step)
    o.send(mido.Message("note_on", channel=ch0, note=64, velocity=100))
    o.send(mido.Message("note_on", channel=ch0, note=67, velocity=100)); t0 = at[64] = time.monotonic()
    time.sleep(1.2 * step); o.send(mido.Message("note_off", channel=ch0, note=64)); held[64] = (time.monotonic() - t0) / step
    time.sleep(2.9 * step); o.send(mido.Message("note_off", channel=ch0, note=67)); held[67] = (time.monotonic() - t0) / step
    time.sleep(0.3)
    press("tap", "REC"); time.sleep(0.2)
    for _ in i.iter_pending():
        pass
    ons, first, durs = {}, {}, {}
    t_end = time.monotonic() + 34 * step + 0.5
    while time.monotonic() < t_end:
        for msg in i.iter_pending():
            now = time.monotonic()
            if msg.type not in ("note_on", "note_off"):
                continue
            key = "D" if dt_ is not None and msg.channel == chan[dt_] - 1 and msg.note == note[dt_] else msg.note if msg.channel == ch0 else None
            if key is None:
                continue
            if msg.type == "note_on" and msg.velocity:
                ons[key] = now; first.setdefault(key, now)
            elif key in ons and key not in durs:
                durs[key] = now - ons.pop(key)
        time.sleep(0.0005)
    press("tap", "STOP"); time.sleep(0.3)
    steps = lit_track(empty, m)
    base = blk_off(empty * 32 + m) + 16
    ent = {}
    for j, s in enumerate(steps):
        e = [byte(S["pool"] + base + MSZ * j + k) for k in range(MSZ)]
        ent[e[1]] = (s, e)
    dent = None
    if dt_ is not None:
        ds = lit_track(empty, dt_)
        if len(ds) == 1:
            dent = [byte(S["pool"] + blk_off(empty * 32 + dt_) + 16 + k) for k in range(DSZ)]
        check(len(ds) == 1, f"one step on drum track T{dt_ + 1}")
    print("  held (steps):", {n: round(h, 2) for n, h in held.items()})
    print("  steps:", {n: (s + 1, [hex(x) for x in e]) for n, (s, e) in ent.items()}, "drum:", dent and [hex(x) for x in dent])
    print("  wire (ms):", {n: round(t * 1000, 1) for n, t in durs.items()})
    check(set(ent) == {60, 62, 64} and len(steps) == 3, "three steps on the melodic track: 60, 62, and the chord on 64")
    sgn = lambda x: x - 256 if x > 127 else x
    hld = lambda e: (e[9] | e[10] << 8) / 128
    for n, want in ((60, held[60]), (62, held[62]), (64, held[67])):
        if n in ent:
            s, e = ent[n]
            check(abs(hld(e) - want) <= 0.05, f"note {n}: held byte {hld(e):.3f} steps, held {want:.3f}")
            check(e[2] >> 6 == 0, f"note {n}: no TIE / SLIDE")
            if n in durs:
                check(abs(durs[n] - hld(e) * step) <= 0.015, f"note {n} on the wire: {durs[n] * 1000:.1f} ms, held {hld(e) * step * 1000:.1f} ms")
            else:
                check(False, f"note {n} heard on the wire")
    if 64 in ent:
        check(sgn(ent[64][1][4]) == 3, "the chord is 64 + 3 (67), its length the LONGER note's")
    offs = [e[8] for s, e in ent.values()] + ([dent[4]] if dent else [])
    if not loose:
        check(all(x == 0 for x in offs), f"quantize on: every start byte 0 ({offs})")
    loop = 16 * step

    def apart(a, b, src):                             # b - a, folded into one loop (+- half a loop)
        d = (src[b] - src[a]) % loop
        return d - loop if d > loop / 2 else d
    for k in [62, 64] + (["D"] if dent else []):
        if k not in first or 60 not in first:
            check(False, f"{k} and 60 heard on the wire"); continue
        wire, played = apart(60, k, first), apart(60, k, at)
        if loose:
            check(abs(wire - played) <= 0.010, f"quantize off: {k} starts {wire * 1000:.1f} ms after 60, played {played * 1000:.1f} ms after")
        else:
            near = min(abs(wire - n * step - w) for n in range(-16, 17) for w in (0, W, -W))
            check(near <= 0.010, f"quantize on: {k} starts {wire * 1000:.1f} ms after 60 = on the grid (within {near * 1000:.1f} ms)")
finally:
    press("tap", "STOP"); time.sleep(0.3)
    press("combo", "SHIFT", "REC"); time.sleep(0.4)
    check(not lit_any(empty), f"SHIFT + REC undid the take: pattern {empty + 1} empty again")
    host(0x0D, old); time.sleep(0.3)
    check(curpat() == old, f"back on pattern {old + 1}")
print("ALL OK" if ok_all else "SOMETHING FAILED")
sys.exit(0 if ok_all else 1)
