"""Live check of FL Studio mode (v0.39f) on the Pi, with the Fire ALREADY started as FL Studio (BROWSER > Start as).
    python3 -B fl_live_check.py <the flashed .elf>
Checks, as a computer sees it: Akai's USB ID + the name FL's script looks for + ONE port; a pad / button / knob pressed
through the remote input (20) comes out as Akai's note / CC; light CCs and a pad colour land on the right LEDs (09 peek);
clock / transport / notes sent in do NOT start or feed the sequencer; a mode-taking host command is refused."""
import os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
try:
    import orc1_midisafe; orc1_midisafe.install()
except Exception:
    pass
import mido

ELF = sys.argv[1]
HDR = [0x7D, 0x4F, 0x52, 0x43]
ok_all = True


def check(cond, label):
    global ok_all
    ok_all &= bool(cond)
    print(("  ok   " if cond else "  FAIL ") + label)


lsusb = subprocess.run(["lsusb"], capture_output=True, text=True).stdout
check("09e8:0043" in lsusb and "1209:0001" not in lsusb, "USB: Akai's ID 09e8:0043 (and FLAME's 1209:0001 gone)")
outs = [n for n in mido.get_output_names() if "FL STUDIO FIRE" in n]
ins = [n for n in mido.get_input_names() if "FL STUDIO FIRE" in n]
print("  ports:", outs)
check(len(outs) == 1 and len(ins) == 1 and not [n for n in mido.get_output_names() if "FLAME seq" in n or "FLAME DAW" in n],   # ("FLAME rtp" = the Pi's rtpMIDI service)
      "ONE port named FL STUDIO FIRE ... (no FLAME seq / FLAME DAW)")
o = mido.open_output(outs[0]); i = mido.open_input(ins[0])
nm = subprocess.run(["arm-none-eabi-nm", ELF], capture_output=True, text=True).stdout
S = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}


def drain():
    return [m for m in i.iter_pending()]


def peek(a):
    drain()
    o.send(mido.Message("sysex", data=HDR + [0x09] + [(a >> (7 * k)) & 0x7F for k in range(5)]))
    end = time.time() + 1
    while time.time() < end:
        for m in i.iter_pending():
            if m.type == "sysex" and list(m.data[:5]) == HDR + [0x09]:
                d = list(m.data)
                return sum((d[10 + k] & 0x7F) << (7 * k) for k in range(5)) & 0xFFFFFFFF
        time.sleep(0.002)
    raise SystemExit("no 09 reply (our read-only SysEx must still work in FL Studio mode)")


def led(n):
    return (peek(S["led_level"] + (n & ~3)) >> (8 * (n & 3))) & 0xFF


def press(*a):
    subprocess.run([sys.executable, "-B", os.path.expanduser("~/fire_fw/fire_press.py")] + list(a), check=True, capture_output=True)


def collect(sec):
    end, got = time.time() + sec, []
    while time.time() < end:
        got += [m for m in i.iter_pending() if m.type != "sysex"]
        time.sleep(0.005)
    return got


# ---- presses out ----
drain()
press("tap", "P0.0"); got = collect(0.5)
check(any(m.type == "note_on" and m.note == 54 and m.velocity == 100 and m.channel == 0 for m in got)
      and any((m.type == "note_off" or (m.type == "note_on" and m.velocity == 0)) and m.note == 54 for m in got),
      f"top-left pad = note 54 on / off, channel 1 ({[str(m) for m in got]})")
press("tap", "ALT"); got = collect(0.5)         # (not PLAY: the ORC's brain takes a Fire named so as a stock one, PLAY = its transport)
check(any(m.type == "note_on" and m.note == 49 and m.velocity == 127 for m in got), f"ALT = note 49 ({[str(m) for m in got]})")
press("turn", "K2", "+3"); got = collect(0.5)
check(any(m.type == "control_change" and m.control == 0x11 and 1 <= m.value <= 63 for m in got), f"knob 2 clockwise = CC 17 1..63 ({[str(m) for m in got]})")
press("turn", "SELECT", "-2"); got = collect(0.5)
check(any(m.type == "control_change" and m.control == 0x76 and m.value >= 65 for m in got), f"SELECT back = CC 118 65..127 ({[str(m) for m in got]})")

# ---- lights in ----
L = {"STOP_Y": 196, "PLAY_G": 195, "PLAY_Y": 194, "ROW_G0": 217, "CHANNEL": 229, "USER1": 231}
o.send(mido.Message("control_change", control=0x34, value=2)); time.sleep(0.1)
check(led(L["STOP_Y"]) > 3, f"CC 34 = 2 lights STOP bright (level {led(L['STOP_Y'])})")
o.send(mido.Message("control_change", control=0x33, value=1)); time.sleep(0.1)
check(led(L["PLAY_G"]) == 3 and led(L["PLAY_Y"]) == 0, f"CC 33 = 1: PLAY colour A dull (A {led(L['PLAY_G'])}, B {led(L['PLAY_Y'])})")
o.send(mido.Message("control_change", control=0x24, value=2)); o.send(mido.Message("control_change", control=0x1B, value=1 | 4)); time.sleep(0.1)
check(led(L["ROW_G0"]) > 3 and led(L["CHANNEL"]) > 3 and led(L["USER1"]) > 3, "CC 24 lights the first MUTE button, CC 1B the KNOB MODE lights")
o.send(mido.Message("sysex", data=[0x47, 0x7F, 0x43, 0x65, 0x00, 0x04, 0x00, 0x7F, 0x00, 0x00])); time.sleep(0.1)   # pad 0 red
red0 = led(((3 - 0) * 6 + 5 - 0) * 8 + 0)
check(red0 > 0, f"Akai pad colour SysEx 65: pad 1 red lit (level {red0})")
for cc in (0x34, 0x33, 0x24, 0x1B):
    o.send(mido.Message("control_change", control=cc, value=0x10 if cc == 0x1B else 0))
o.send(mido.Message("sysex", data=[0x47, 0x7F, 0x43, 0x65, 0x00, 0x04, 0x00, 0x00, 0x00, 0x00]))

# ---- the sequencer stays deaf ----
pl = S["playing"]; ep = S["ext_playing"]
def flag(a):
    return (peek(a & ~3) >> (8 * (a & 3))) & 0xFF
o.send(mido.Message("start")); [o.send(mido.Message("clock")) for _ in range(48)]
o.send(mido.Message("note_on", channel=9, note=36, velocity=127)); time.sleep(0.3)
got = collect(0.4)
check(flag(pl) == 0 and flag(ep) == 0 and not [m for m in got if m.type in ("note_on", "clock", "start")],
      f"MIDI start + clock + a note in: the sequencer neither starts nor sends anything ({[str(m) for m in got][:5]})")
o.send(mido.Message("stop"))
o.send(mido.Message("sysex", data=HDR + [0x21, 0x01])); time.sleep(0.3)
got = [m for m in i.iter_pending() if m.type == "sysex" and list(m.data[:6]) == HDR + [0x21]]
check(not got and flag(S["hostm"]) == 0, "ORC mode (host 21 01) is refused: nothing takes the Fire from FL")
print("ALL OK" if ok_all else "SOMETHING FAILED")
sys.exit(0 if ok_all else 1)
