"""v0.40 mutation check for ctl_test: break each new rule in ctl.c (hold set, per-step velocity) in a temp copy;
ctl_test must turn red for every one.    python3 -B ctl_mutate_v040.py ."""
import os, shutil, subprocess, sys, tempfile
src = sys.argv[1]
d = tempfile.mkdtemp()
for f in ("ctl.c", "ctl.h", "ctl_test.c"):
    shutil.copy(os.path.join(src, f), d)
CC = ["cc", "-O2", "-Wall", "-I", d, "-o", os.path.join(d, "t"), os.path.join(d, "ctl_test.c"), os.path.join(d, "ctl.c")]


def run():
    if subprocess.run(CC, capture_output=True).returncode:
        return "nobuild"
    return "red" if subprocess.run([os.path.join(d, "t")], capture_output=True).returncode else "GREEN"


if run() != "GREEN":
    print("the unmutated copy fails: nothing measured"); sys.exit(1)
M = [
    # v0.49a (public issue 6): a long hold is a look, not a tap
    ("int ctl_held_long(uint32_t at, uint32_t now_ms) { return (uint32_t)(now_ms - at) >= CTL_TAP_MS; }",
     "int ctl_held_long(uint32_t at, uint32_t now_ms) { return (uint32_t)(now_ms - at) > CTL_TAP_MS; }"),     # off by one
    ("int ctl_held_long(uint32_t at, uint32_t now_ms) { return (uint32_t)(now_ms - at) >= CTL_TAP_MS; }",
     "int ctl_held_long(uint32_t at, uint32_t now_ms) { return (int32_t)now_ms - (int32_t)at >= (int32_t)CTL_TAP_MS && now_ms > at; }"),   # breaks on wrap
    ("if (ctl_held_long(h->e[i].at, now_ms)) h->e[i].turned = 1; }", "if (0) h->e[i].turned = 1; }"),          # a long hold erases again
    ("if (ctl_held_long(h->e[i].at, now_ms)) h->e[i].turned = 1; }", "if (ctl_held_long(h->e[0].at, now_ms)) h->e[i].turned = 1; }"),   # all age with the oldest
    ("        return e.was_lit && !e.turned;", "        return e.was_lit;"),                    # an edited step erased on release
    ("        return e.was_lit && !e.turned;", "        return !e.turned;"),                    # a step the press lit erased
    ("void ctl_hold_turned(ctl_hold_t *h) { for (int i = 0; i < h->n; i++) h->e[i].turned = 1; }",
     "void ctl_hold_turned(ctl_hold_t *h) { if (h->n) h->e[h->n - 1].turned = 1; }"),        # only the newest marked
    ("    e->pad = (int8_t)pad; e->t = (int8_t)t; e->s = (uint8_t)s; e->was_lit = was_lit ? 1 : 0; e->turned = 0;",
     "    e->pad = (int8_t)pad; e->t = (int8_t)t; e->s = (uint8_t)s; e->was_lit = was_lit ? 1 : 0; e->turned = h->n ? h->e[0].turned : 0;"),   # a late joiner inherits
    ("    if (h->n >= CTL_HOLD_MAX) return -1;", "    if (h->n >= CTL_HOLD_MAX) h->n--;"),     # overflow overwrites
    ("        if (h->e[i].pad == pad) {                   /* (a repeat press", "        if (0) {                   /* (a repeat press"),
    ("int ctl_step_vel(int level_vel, int vel) { return vel > 0 ? (vel > 127 ? 127 : vel) : level_vel; }",
     "int ctl_step_vel(int level_vel, int vel) { (void)vel; return level_vel; }"),
    ("int ctl_step_vel(int level_vel, int vel) { return vel > 0 ? (vel > 127 ? 127 : vel) : level_vel; }",
     "int ctl_step_vel(int level_vel, int vel) { return vel > 0 ? vel : level_vel; }"),
    ("return v < 1 ? 1 : v > 127 ? 127 : v; }", "return v < 0 ? 0 : v > 127 ? 127 : v; }"),
    ("return v < 1 ? 1 : v > 127 ? 127 : v; }", "return v < 1 ? 1 : v; }"),
    ("    int k = (vel * vel * 7 + 127 * 127 / 2) / (127 * 127);", "    int k = (vel * 7 + 63) / 127;"),
    ("    return k < 1 ? 1 : k > 7 ? 7 : k;", "    return k > 7 ? 7 : k;"),
]
red = 0
p = os.path.join(d, "ctl.c")
orig = open(p, encoding="utf-8", newline="").read()
base = orig.replace("\r\n", "\n")
for a, b in M:
    if a not in base:
        print("NOT APPLIED:", a[:70]); continue
    open(p, "w", encoding="utf-8", newline="").write(base.replace(a, b, 1))
    r = run(); red += r != "GREEN"
    print(f"{r:7} {b.strip()[:70]}")
    open(p, "w", encoding="utf-8", newline="").write(orig)
print(f"{red}/{len(M)} mutations red")
shutil.rmtree(d)
sys.exit(0 if red == len(M) else 1)
