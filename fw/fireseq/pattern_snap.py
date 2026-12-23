"""Read-only snapshot of everything the sequencer holds, off the RUNNING Fire (09 peek), for before / after a flash:
every lit step of every pattern (step number + its entry bytes), every track length, the whole settings struct G.
Understands both step layouts: up to v0.39m (a fixed `map` array) and v0.39s on (each used block's map in the pool).
    python3 -B pattern_snap.py <the RUNNING build's .elf> <out.json>
    python3 -B pattern_snap.py --compare a.json b.json        (exit 0 = identical)
v0.40 grew each step by a velocity byte (drum 3 -> 4, melodic 6 -> 7) and the settings struct (568 -> 620, appended),
v0.43 melodic steps by the chord's 4th note (7 -> 8) and the settings by the slots' 4th notes (620 -> 628), v0.49
melodic steps by start + held (8 -> 11) and drum steps by start (4 -> 5), settings unchanged (rec_loose took a reserved byte): on the pool-maps layout the entry size is read off each block):
comparing across that, a step counts as the same when the shorter entry is a prefix of the longer one and the extra
bytes are 0 (an old step loads with velocity 0 = its level), and the settings over the shorter length."""
import json, os, subprocess, sys, time

if sys.argv[1] == "--compare":
    a, b = (json.load(open(f)) for f in sys.argv[2:4])
    same = True
    n_g = min(len(a["G"]), len(b["G"]))
    if a["G"][:n_g] != b["G"][:n_g]:
        same = False; print("DIFFERENT: G")
    if len(a["G"]) != len(b["G"]):
        print(f"(settings compared over the first {n_g // 2} bytes: {len(a['G']) // 2} vs {len(b['G']) // 2})")
    if a["len"] != b["len"]:
        same = False; print("DIFFERENT: len")

    def entry_same(x, y):
        if x == y:
            return True
        if x is None or y is None or len(x) != len(y):
            return False
        for (s1, e1), (s2, e2) in zip(x, y):
            short, long_ = sorted((e1, e2), key=len)
            if s1 != s2 or not long_.startswith(short) or set(long_[len(short):]) - {"0"}:
                return False
        return True
    if a["steps"] != b["steps"]:
        for k in sorted(set(a["steps"]) | set(b["steps"])):
            if not entry_same(a["steps"].get(k), b["steps"].get(k)):
                same = False
                print(f"DIFFERENT: pattern/track {k}: {a['steps'].get(k)} vs {b['steps'].get(k)}")
    n = sum(len(v) for v in a["steps"].values())
    print(f"{'IDENTICAL' if same else 'NOT identical'}: {len(a['steps'])} tracks with steps, {n} lit steps, "
          f"{len(a['G']) // 2} settings bytes, {len(a['len']) // 2} track lengths")
    sys.exit(0 if same else 1)

sys.path.insert(0, os.path.expanduser("~/orc/orc1"))
try:
    import orc1_midisafe; orc1_midisafe.install()
except Exception:
    pass
import mido
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midi_retry  # noqa: F401  (a port vanishing mid-listing)

ELF, OUT = sys.argv[1], sys.argv[2]
HDR = [0x7D, 0x4F, 0x52, 0x43]
out = subprocess.run(["arm-none-eabi-nm", "-S", ELF], capture_output=True, text=True).stdout
S, SZ = {}, {}
for l in out.splitlines():
    p = l.split()
    if len(p) == 4:
        S[p[3]] = int(p[0], 16); SZ[p[3]] = int(p[1], 16)
    elif len(p) == 3:
        S[p[2]] = int(p[0], 16)
o = mido.open_output(next(n for n in mido.get_output_names() if "FLAME seq" in n))
i = mido.open_input(next(n for n in mido.get_input_names() if "FLAME seq" in n))
cache = {}


def word(a):
    if a in cache:
        return cache[a]
    for _ in i.iter_pending():
        pass
    o.send(mido.Message("sysex", data=HDR + [0x09] + [(a >> (7 * k)) & 0x7F for k in range(5)]))
    end = time.time() + 1
    while time.time() < end:
        for m in i.iter_pending():
            if m.type == "sysex" and list(m.data[:5]) == HDR + [0x09]:
                d = list(m.data)
                cache[a] = sum((d[10 + k] & 0x7F) << (7 * k) for k in range(5)) & 0xFFFFFFFF
                return cache[a]
        time.sleep(0.001)
    raise SystemExit("no 09 reply")


def mem(a, n):
    return bytes((word((a + j) & ~3) >> (8 * ((a + j) & 3))) & 0xFF for j in range(n))


PATS, TRACKS = 32, 32
off_b = mem(S["off"], 2 * (PATS * TRACKS + 1))
off = [off_b[2 * j] | off_b[2 * j + 1] << 8 for j in range(PATS * TRACKS + 1)]
old_layout = "map" in S
steps = {}
for k in range(PATS * TRACKS):
    p, t = divmod(k, TRACKS)
    if old_layout:
        mb = mem(S["map"] + 16 * k, 16); data = S["pool"] + off[k]
    else:
        if off[k + 1] == off[k]:
            continue
        mb = mem(S["pool"] + off[k], 16); data = S["pool"] + off[k] + 16
    lit = [w * 32 + b for w in range(4) for b in range(32) if (int.from_bytes(mb[4 * w:4 * w + 4], "little") >> b) & 1]
    if not lit:
        continue
    # entry sizes by the settings struct's size (2026-12-01: the "key_triad" symbol test broke under LTO, which inlines it):
    # 568 = up to v0.39 (6 / 3), 620 = v0.40-v0.42 (7 / 4, + velocity), 628 = v0.43 on (8 / 4, + the chord's 4th note)
    gsz = SZ.get("G", 0)
    e = (8 if gsz >= 628 else 7 if gsz >= 620 else 6) if 16 <= t < 24 else (4 if gsz >= 620 else 3)
    if not old_layout:  # v0.49: a block = its 16-byte map + its entries, so the block's size says the entry size
        bsz = off[k + 1] - off[k] - 16
        if bsz % len(lit):
            raise SystemExit(f"block {p + 1}/{t + 1}: {bsz} bytes is not {len(lit)} whole entries")
        e = bsz // len(lit)
    ent = mem(data, e * len(lit))
    steps[f"{p + 1}/{t + 1}"] = [[s, ent[e * j:e * j + e].hex()] for j, s in enumerate(lit)]
snap = {"elf": os.path.basename(ELF), "layout": "old" if old_layout else "pool-maps",
        "G": mem(S["G"], SZ["G"]).hex(), "len": mem(S["steps_len"], PATS * TRACKS).hex(), "steps": steps}
json.dump(snap, open(OUT, "w"), indent=0)
print(f"{OUT}: layout {snap['layout']}, {len(steps)} tracks with steps, {sum(len(v) for v in steps.values())} lit steps, "
      f"settings {SZ['G']} bytes, pool used {off[-1]}")
