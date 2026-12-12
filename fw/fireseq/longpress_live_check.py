"""Live check for v0.49a (public issue 6: a long hold is a look, not a tap), on the Pi with the Fire on it.
    python3 -B longpress_live_check.py <the flashed .elf>

Presses go through the Fire's own code (host command 20, fire_press.py); the mutes are read back from RAM (09 peek)
and the lit steps counted off the running Fire (pattern_snap.py). Leaves the mutes as it found them and the step it
uses back as it was (a lit step it borrows comes back at its level, its other settings reset). Run it stopped, in STEP mode, with nobody touching the Fire."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "v040_live_check.py"), encoding="utf-8").read()
exec(_src[:_src.index("def levels():")])           # its helpers: check, peek, g, mute_bit, run, tap, to_step


def lit():
    f = tempfile.NamedTemporaryFile(suffix=".json", delete=False); f.close()
    subprocess.run([sys.executable, "-B", os.path.join(HERE, "pattern_snap.py"), ELF, f.name], check=True, capture_output=True)
    n = sum(len(v) for v in json.load(open(f.name))["steps"].values())
    os.unlink(f.name)
    return n


def mutes():
    return [mute_bit(t) for t in range(32)]


to_step()
check(mode() == 0, "in STEP mode")

# ---- mute buttons ----
m0 = mutes()
run("hold ROW1 700\nwait 150")
check(mutes() == m0, "row 1 held 0.7 s and let go: nothing muted (a look)")
run("hold ROW1 250\nwait 150")
m1 = mutes()
check(m1 != m0, "row 1 held 0.25 s: still a tap, the mute flips")
tap("ROW1")
check(mutes() == m0, "tap again: back as it was")

# ---- a lit step ----
pad, was_lit = None, False
for p in ("P0.15", "P0.14", "P0.13", "P0.12", "P1.15", "P1.14"):
    n0 = lit(); tap(p); n1 = lit()
    if n1 == n0 + 1:
        pad = p; break                              # it was unlit: the tap lit it
    if n1 == n0 - 1:
        tap(p)                                      # it was lit: light it again and borrow it
        if lit() == n0:
            pad, was_lit = p, True; break
check(pad is not None, f"found a pad to use ({pad}, {'lit' if was_lit else 'unlit'} before)")
if pad:
    n = lit()
    run(f"hold {pad} 700\nwait 150")
    check(lit() == n, "a lit step held 0.7 s and let go: it stays (a look)")
    run(f"hold {pad} 250\nwait 150")
    check(lit() == n - 1, "a lit step held 0.25 s: still a tap, it turns off")
    if was_lit:
        tap(pad)
        check(lit() == n, "the borrowed step is back")

print("ALL OK" if ok_all else "FAILED")
sys.exit(0 if ok_all else 1)
