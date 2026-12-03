"""Mutation check for steps_test.c (v0.39s: maps live in the pool): break each rule of the new layout in a temp copy of
steps.c; steps_test must go red for every one.    python3 -B steps_mutate.py ."""
import os, shutil, subprocess, sys, tempfile
src = sys.argv[1]
d = tempfile.mkdtemp()
for f in ("steps.c", "steps.h", "steps_test.c"):
    shutil.copy(os.path.join(src, f), d)
CC = ["gcc", "-O2", "-Wall", "-fsanitize=bounds", "-fsanitize-undefined-trap-on-error", "steps_test.c", "steps.c", "-o", "t"]


def red():
    if subprocess.run(CC, cwd=d, capture_output=True).returncode:
        return True                                   # does not build: red too (but say so)
    try:
        return subprocess.run(["./t"], cwd=d, capture_output=True, timeout=120).returncode != 0
    except subprocess.TimeoutExpired:
        return True


if red():
    print("the unmutated copy fails: nothing measured"); sys.exit(1)
M = [
 ('            if ((uint32_t)(off[k + 1] - off[k]) == ST_MAPB + e) close_gap(off[k], ST_MAPB + e, k);', '            if (0) close_gap(off[k], ST_MAPB + e, k);'),
 ('        uint32_t need = e + (first ? ST_MAPB : 0);', '        uint32_t need = e;'),
 ('    for (int t = 0; t < ST_TRACKS; t++) if (used_blk(blk(p, t))) n -= ST_MAPB;', '    (void)p;'),
 ('if (d < tstart + dl) { v = pool[off[k] + ST_MAPB + d - tstart]; break; }', 'if (d < tstart + dl) { v = pool[off[k] + d - tstart]; break; }'),
 ('        memcpy(dst + at, pool + off[k] + ST_MAPB, dl);', '        memcpy(dst + at, pool + off[k], dl);'),
 ('        if (count4(m[t])) need += ST_MAPB + count4(m[t]) * esize(t);', '        need += count4(m[t]) * esize(t);'),
 ('        if (!c) continue;                           /* an empty track: an empty block */', '        if (!c) { dstp += ST_MAPB; continue; }'),
 ('    for (int p = 0; p < ST_PATTERNS; p++) if (used_blk(blk(p, t))) return false;', '    for (int p = 0; p < 1; p++) if (used_blk(blk(p, t))) return false;'),
 ('    unpack(t, pool + off[blk(p, t)] + ST_MAPB + rank(p, t, s) * esize(t), o);', '    unpack(t, pool + off[blk(p, t)] + rank(p, t, s) * esize(t), o);'),
 ('    if (!used_blk(k)) return 0;', '    (void)0;'),
]
n_red = 0
for a, b in M:
    p = os.path.join(d, "steps.c"); s = open(p, encoding="utf-8", newline="").read()
    if a not in s:
        print("NOT APPLIED:", a[:70]); continue
    open(p, "w", encoding="utf-8", newline="").write(s.replace(a, b, 1))
    r = red(); n_red += r
    print("red  " if r else "GREEN", a.strip()[:80])
    open(p, "w", encoding="utf-8", newline="").write(s)
print(f"{n_red}/{len(M)} mutations red")
shutil.rmtree(d)
sys.exit(0 if n_red == len(M) else 1)
