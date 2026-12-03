"""Read-only: the Fire's current pattern + the lit steps of the given patterns (track, step, level byte), from RAM.
    python3 -B pat_peek.py <elf> <pattern 1-32> [...]"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
try:
    import orc1_midisafe; orc1_midisafe.install()
except Exception:
    pass
import mido

HDR = [0x7D, 0x4F, 0x52, 0x43]
nm = subprocess.run(["arm-none-eabi-nm", sys.argv[1]], capture_output=True, text=True).stdout
S = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
o = mido.open_output(next(n for n in mido.get_output_names() if ("FLAME seq" in n or "ORC FW seq" in n)))
i = mido.open_input(next(n for n in mido.get_input_names() if ("FLAME seq" in n or "ORC FW seq" in n)))


def peek(a):
    for _ in i.iter_pending():
        pass
    o.send(mido.Message("sysex", data=HDR + [0x09] + [(a >> (7 * k)) & 0x7F for k in range(5)]))
    end = time.time() + 1
    while time.time() < end:
        for m in i.iter_pending():
            if m.type == "sysex" and list(m.data[:5]) == HDR + [0x09]:
                d = list(m.data)
                return sum((d[10 + k] & 0x7F) << (7 * k) for k in range(5)) & 0xFFFFFFFF
        time.sleep(0.002)
    raise SystemExit("no 09 reply")


def pbyte(a):
    return (peek(a & ~3) >> (8 * (a & 3))) & 0xFF


def u16(base, k):
    w = peek(base + 2 * (k & ~1))
    return (w >> 16) if k & 1 else (w & 0xFFFF)


print("current pattern:", ((peek(S["G"]) >> 16) & 0xFF) + 1)
for p1 in map(int, sys.argv[2:]):
    p = p1 - 1
    for t in range(32):
        k = p * 32 + t
        if "map" in S:                          # up to v0.39m: map[p][t][4] uint32, entries at pool + off
            words = [peek(S["map"] + 16 * k + 4 * w) for w in range(4)]; skip = 0
        else:                                   # v0.39s on: a used block = [its 16-byte map][entries], an empty one 0 bytes
            o0, o1 = u16(S["off"], k), u16(S["off"], k + 1)
            words = [int.from_bytes(bytes(pbyte(S["pool"] + o0 + 4 * w + j) for j in range(4)), "little") if o1 > o0 else 0
                     for w in range(4)]
            skip = 16
        steps = [w * 32 + b for w in range(4) for b in range(32) if words[w] >> b & 1]
        if steps:
            base = u16(S["off"], p * 32 + t) + skip
            size = 7 if 16 <= t < 24 else 4     # v0.40 entry sizes (M1-M8 = tracks 16-23); v0.39 and older: 6 / 3
            levels = []
            for j, s in enumerate(steps):
                a = S["pool"] + base + j * size
                levels.append((peek(a & ~3) >> (8 * (a & 3))) & 0xFF)
            print(f"pattern {p1} T{t + 1}: steps {[s + 1 for s in steps]} first bytes {[hex(v) for v in levels]}")
