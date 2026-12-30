"""Live check for v0.51b, on the Pi with the Fire on it and the brain running (it is the host): one tap on PATTERN/SONG = host
mode, held = the song editor, no lights in between, SHIFT + chord pad = 4 notes.   python3 -B v051b_live_check.py <the RUNNING build's .elf>
Run it stopped, nobody touching the Fire. It presses through host command 20 and ends in the view it began in."""
import os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
import orc1_midisafe; orc1_midisafe.install()
import mido
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
S = {p[3]: int(p[0], 16) for p in (l.split() for l in subprocess.run(["arm-none-eabi-nm", "-S", sys.argv[1]], capture_output=True, text=True).stdout.splitlines()) if len(p) == 4}
H = [0x7D, 0x4F, 0x52, 0x43]
o = mido.open_output(next(x for x in mido.get_output_names() if "FLAME seq" in x))
i = mido.open_input(next(x for x in mido.get_input_names() if "FLAME seq" in x))
notes, bad = [], 0


def ck(c, m):
    global bad
    bad += not c; print(("  ok   " if c else "  FAIL ") + m, flush=True)


def peek(a):
    ad = [(a >> 7 * k) & 127 for k in range(5)]
    for _ in range(4):
        o.send(mido.Message("sysex", data=H + [9] + ad)); t = time.time() + 0.4
        while time.time() < t:
            for m in i.iter_pending():
                if m.type in ("note_on", "note_off"): notes.append(m)
                elif m.type == "sysex" and list(m.data[:10]) == H + [9] + ad:
                    return sum((m.data[10 + k] & 127) << 7 * k for k in range(5)) & 0xFFFFFFFF
            time.sleep(0.0005)
    sys.exit("FAIL no answer to a peek")


b = lambda n: peek(S[n] & ~3) >> 8 * (S[n] & 3) & 255
def press(*names, ms=80):
    subprocess.run([sys.executable, "-B", os.path.join(HERE, "fire_press.py"), *(["combo", *names] if len(names) > 1 else ["hold", names[0], str(ms / 1000)])], check=True, capture_output=True)
L = S["led_level"]
lit = lambda: [peek(L + k) for k in range(0, 224, 4)]

ck(not b("playing") and not b("hostm") and b("bar_msgs") == 1, "stopped, not in host mode, the brain has announced itself")
m0, v0 = b("mode"), b("trkvol"); before = lit()
press("PATSONG"); time.sleep(.3); ck(b("hostm") == 1 and not b("song_edit"), "one tap = host mode"); inh = lit(); ck(inh != before and any(inh), "the ORC's lights are on it")
time.sleep(7); ck(b("hostm") == 1, "still there after 7 s")
press("PATSONG"); time.sleep(.3); ck(not b("hostm") and b("mode") == m0 and b("trkvol") == v0, "tap again = back in the same view")
press("PATSONG", ms=700); time.sleep(.2); ck(b("song_edit") == 1 and not b("hostm"), "held = the song editor")
press("PATSONG", ms=700); time.sleep(.2); ck(not b("song_edit") and b("mode") == m0 and b("trkvol") == v0, "held again = back")
for _ in range(3):
    if b("mode") == 6: break
    press("NOTE"); time.sleep(.1)
if b("mode") == 6:
    b("mode"); notes.clear(); press("P3.0"); time.sleep(.2); b("mode"); a = {m.note for m in notes if m.type == "note_on" and m.velocity}
    notes.clear(); press("SHIFT", "P3.0"); time.sleep(.2); b("mode"); s = {m.note for m in notes if m.type == "note_on" and m.velocity}
    off = {m.note for m in notes if m.type == "note_off" or (m.type == "note_on" and not m.velocity)}
    ck(len(a) == 3 and len(s) == 4 and a < s and s <= off, f"chord pad = {sorted(a)}, with SHIFT = {sorted(s)}, all let go")
else: ck(False, "CHORD mode not reached")
NM = {0: "STEP", 1: "NOTE", 2: "DRUM", 3: "PERFORM", 4: "DRUM", 6: "NOTE", 7: "PERFORM"}
for _ in range(3):
    if b("mode") == m0 and b("trkvol") == v0: break
    press(NM[m0]); time.sleep(.1)
ck(b("mode") == m0 and not b("hostm"), "left in the view it began in")
print("ALL OK" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
