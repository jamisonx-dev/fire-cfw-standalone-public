"""Mutation check for hostm_test.c's FL Studio mode checks (v0.39f): break each rule of hm_fl_input / hm_cc in a temp
copy of hostm.c; hostm_test must go red for every one.    python3 -B fl_mutate.py ."""
import os, shutil, subprocess, sys, tempfile
src = sys.argv[1]
d = tempfile.mkdtemp()
for f in os.listdir(src):
    if f.endswith((".c", ".h")):
        shutil.copy(os.path.join(src, f), d)
CC = ["gcc", "-O2", "-Wall", "-I.", "-fsanitize=bounds", "-fsanitize-undefined-trap-on-error", "hostm_test.c", "hostm.c", "-o", "t"]


def red():
    if subprocess.run(CC, cwd=d, capture_output=True).returncode:
        return True
    return subprocess.run(["./t"], cwd=d, capture_output=True, timeout=60).returncode != 0


if red():
    print("the unmutated copy fails: nothing measured"); sys.exit(1)
M = [
 ("    out[0] = m[1] ? 0x90 : 0x80;", "    out[0] = 0x90;"),
 ("    out[2] = m[1];", "    out[2] = 100;"),
 ("    if (b == HM_NOLED) { fl_set(a, v == 0 ? 0 : v == 1 ? dull : full); return; }", "    if (b == HM_NOLED) { fl_set(a, v ? full : 0); return; }"),
 ("    fl_set(a, v == 1 ? dull : v == 3 ? full : 0);", "    fl_set(a, v == 1 ? full : v == 3 ? full : 0);"),
 ("    fl_set(b, v == 2 ? dull : v == 4 ? full : 0);", "    fl_set(b, v == 4 ? full : 0);"),
 ("{0x33, LED_PLAY_G, LED_PLAY_Y},", "{0x33, LED_PLAY_Y, LED_PLAY_G},"),
 ("    {0x35, LED_REC_G, LED_REC_Y},", "    {0x35, LED_REC_G, HM_NOLED},"),
 ("    if (cc >= 0x24 && cc <= 0x27) { fl_led(LED_ROW_G[cc - 0x24], HM_NOLED, v); return 1; }", "    if (cc >= 0x24 && cc <= 0x26) { fl_led(LED_ROW_G[cc - 0x24], HM_NOLED, v); return 1; }"),
 ("fl_led(LED_ROWSIDE_R[cc - 0x28], LED_ROWSIDE_G[cc - 0x28], v)", "fl_led(LED_ROWSIDE_G[cc - 0x28], LED_ROWSIDE_R[cc - 0x28], v)"),
 ("!(v & 0x10) && (v >> k & 1)", "(v >> k & 1)"),
 ("    return 0;\n}", "    fl_set(LED_STOP_Y, MAXF); return 0;\n}"),
]
n_red = 0
p = os.path.join(d, "hostm.c")
s = open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
for a, b in M:
    if a not in s:
        print("NOT APPLIED:", a[:70]); continue
    open(p, "w", encoding="utf-8", newline="").write(s.replace(a, b, 1) if a != "    return 0;\n}" else s[::-1].replace(a[::-1], b[::-1], 1)[::-1])
    r = red(); n_red += r
    print("red  " if r else "GREEN", a.strip()[:80].replace("\n", " "))
    open(p, "w", encoding="utf-8", newline="").write(s)
print(f"{n_red}/{len(M)} mutations red")
shutil.rmtree(d)
sys.exit(0 if n_red == len(M) else 1)
