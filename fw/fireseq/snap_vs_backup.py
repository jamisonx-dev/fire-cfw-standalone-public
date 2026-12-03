"""Compare a pattern_snap.py snapshot of the RUNNING Fire with the patterns + settings SAVED in a full-chip backup
(fire_release.sh takes one right before every flash). Decodes the backup's sector 5 itself (store2 + the v3 pattern
record format, steps.h), independent of the firmware's own loader: so after a flash that changes the step layout it
proves the new firmware loaded every saved step. A step counts as the same when the saved entry is a prefix of the
live one and the live one's extra bytes are 0 (fields are only ever appended), and the settings over the saved length.
    python3 -B snap_vs_backup.py <full_chip_before_X.bin> <after.json>        (exit 0 = identical)
Written 2026-12-01 for v0.43 (melodic entries 7 -> 8 bytes, settings 620 -> 628)."""
import json, struct, sys

SECTOR5, AREA = 0x20000, 128 * 1024
KIND_GLOBAL, KIND_PAT0, PATTERNS = 0, 17, 32

img = open(sys.argv[1], "rb").read()
snap = json.load(open(sys.argv[2]))
area = img[SECTOR5:SECTOR5 + AREA]
newest = {}
for off in range(0, AREA - 32, 256):
    magic, kind, ln, seq, crc, commit = struct.unpack_from("<4sHHIII", area, off)
    if magic != b"ORC3" or commit != 0 or off + 32 + ln > AREA:
        continue
    if kind not in newest or seq > newest[kind][0]:
        newest[kind] = (seq, area[off + 32:off + 32 + ln])

same = True
g_saved = newest[KIND_GLOBAL][1]
g_live = bytes.fromhex(snap["G"])
if g_live[:len(g_saved)] != g_saved:
    same = False
    diff = [i for i in range(len(g_saved)) if g_saved[i] != g_live[i]]
    print(f"DIFFERENT: settings, {len(diff)} bytes, first at {diff[:8]}")
if any(g_live[len(g_saved):]):
    print(f"(settings past the saved {len(g_saved)} bytes are not all 0: {g_live[len(g_saved):].hex()})")
print(f"settings: saved {len(g_saved)} bytes, live {len(g_live)}")

n_steps = n_tracks = 0
for p in range(PATTERNS):
    rec = newest.get(KIND_PAT0 + p, (0, None))[1]
    tracks = {}
    lens = [0] * 32
    if rec:
        fmt, dsz, msz, nt = rec[0], rec[1], rec[2], rec[3]
        assert fmt == 3, f"pattern {p + 1}: record format {fmt}"
        lens = list(rec[4:4 + nt]) + [0] * (32 - nt)
        maps = rec[4 + nt:4 + 17 * nt]
        d = 4 + 17 * nt
        for t in range(nt):
            words = struct.unpack_from("<4I", maps, 16 * t)
            lit = [w * 32 + b for w in range(4) for b in range(32) if words[w] >> b & 1]
            sz = msz if 16 <= t < 24 else dsz
            if lit:
                tracks[t] = [(s, rec[d + j * sz:d + j * sz + sz]) for j, s in enumerate(lit)]
            d += sz * len(lit)
        assert d == len(rec), f"pattern {p + 1}: record length {len(rec)} vs decoded {d}"
    for t in range(32):
        live = snap["steps"].get(f"{p + 1}/{t + 1}")
        saved = tracks.get(t)
        if not live and not saved:
            continue
        n_tracks += 1
        ok = live is not None and saved is not None and len(live) == len(saved)
        if ok:
            for (s1, e1), (s2, e2) in zip(saved, live):
                e2 = bytes.fromhex(e2)
                n_steps += 1
                if s1 != s2 or e2[:len(e1)] != e1 or any(e2[len(e1):]):
                    ok = False
        if not ok:
            same = False
            print(f"DIFFERENT: pattern {p + 1} track {t + 1}: saved {[(s, e.hex()) for s, e in saved or []]} live {live}")
    live_lens = list(bytes.fromhex(snap["len"])[p * 32:(p + 1) * 32])   # steps_len[p][0..31]
    if live_lens != lens:
        same = False
        print(f"DIFFERENT: pattern {p + 1} track lengths")

print(("IDENTICAL" if same else "NOT identical") + f": {n_tracks} tracks with steps, {n_steps} lit steps")
sys.exit(0 if same else 1)
