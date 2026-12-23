"""Measure v0.50 (public PR 8) on the RUNNING Fire by the MIDI it sends: step timing 0 / +32 / +64 / early, early hits
across the loop end, row shift + undo, SELECT push = audition. Uses pattern 26 (must be empty), doubles the tempo while it
runs, puts everything back. The Fire: stopped, STEP mode, first page, top rows. About 1 min.
    py timing_live_check.py <symbols: arm-none-eabi-nm of the RUNNING build's .elf>"""
import os, sys, time, mido
NM = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fire_press as P
nm = {l.split()[-1]: int(l.split()[0], 16) for l in open(NM) if len(l.split()) >= 3}
f = P.Fire(); H = P.HDR; res = []; ok_all = True
def ask(*fr):
    with f.lock:
        for _ in f.i.iter_pending(): pass
        f.o.send(mido.Message('sysex', data=H + list(fr))); e = time.time() + 1
        while time.time() < e:
            for m in f.i.iter_pending():
                if m.type == 'sysex' and list(m.data[:5]) == H + [fr[0]]: return list(m.data)
            time.sleep(.0005)
    raise RuntimeError('no answer to %x' % fr[0])
def w(n, o=0):
    a = nm[n] + o; d = ask(9, *[(a & ~3) >> (7 * k) & 127 for k in range(5)])
    return (sum((d[10 + k] & 127) << (7 * k) for k in range(5)) >> (8 * (a & 3))) & 255
def st(r=0):
    b = (ask(7, 1) if r else ask(7))[5:]; return dict(unsaved=b[5], playing=b[8], stack=b[14] << 7 | b[15], loop=b[18] << 7 | b[19])
def listen(s):
    out = []; e = time.time() + s; nk = time.time() + 1
    with f.lock:
        while time.time() < e:
            if time.time() > nk: f.o.send(mido.Message('sysex', data=H + [0x20, 0, 1])); nk += 1   # keep-alive
            for m in f.i.iter_pending():
                if m.type in ('note_on', 'note_off'): out.append((time.time(), m.type == 'note_on' and m.velocity > 0, m.channel + 1, m.note, m.velocity))
            time.sleep(.0002)
    return out
def check(name, good, info=''):
    global ok_all; ok_all &= bool(good); res.append((name, bool(good), str(info))); print('OK  ' if good else 'FAIL', name, info, flush=True)
def med(x): x = sorted(x); return x[len(x) // 2] if x else None
G = lambda o: w('G', o)
def play(secs):
    f.tap('PLAY'); n = listen(secs); f.tap('STOP'); time.sleep(.25); return n
def gaps(n, a, b):
    """median ms from each hit of note a to the next hit of note b, plus counts"""
    on = [(t, k) for t, u, c, k, v in n if u]; g = []
    for i, (t, k) in enumerate(on):
        if k == a:
            nx = [u for u, q in on[i + 1:] if q == b][:1]
            if nx: g.append((nx[0] - t) * 1000)
    return med(g), len([1 for _, k in on if k == a]), len([1 for _, k in on if k == b]), g
S = st(1); print('start', S, 'mode', w('mode'), 'view', w('view_top'), 'page', w('page'))
if S['playing']: f.close(); sys.exit('it is playing: not touching it')
cur = None
try:
    cur = G(2); bpm = G(0) | G(1) << 8; swing = G(3); STEP = 15000 / bpm; U = STEP / 128
    print('pattern', cur + 1, 'bpm', bpm, 'swing', swing, 'step ms', round(STEP, 1))
    if (w('mode'), w('view_top'), w('page')) != (0, 0, 0): raise RuntimeError('not on the first STEP page')
    def mem(a, n):
        d = {}
        for q in range(a & ~3, a + n, 4):
            r = ask(9, *[q >> (7 * k) & 127 for k in range(5)]); v = sum((r[10 + k] & 127) << (7 * k) for k in range(5))
            for k in range(4): d[q + k] = v >> (8 * k) & 255
        return bytes(d[a + k] for k in range(n))
    def snap():
        """pattern 26's drum tracks only: {'26/<track>': [[step, entry hex]]} (same layout as pattern_snap.py)"""
        o = mem(nm['off'] + 2 * 25 * 32, 66); o = [o[2 * k] | o[2 * k + 1] << 8 for k in range(33)]; r = {}
        for t in range(32):
            if o[t + 1] == o[t]: continue
            b = mem(nm['pool'] + o[t], o[t + 1] - o[t]); lit = [q for q in range(128) if b[q >> 3] >> (q & 7) & 1]
            if lit: e = (len(b) - 16) // len(lit); r['26/%d' % (t + 1)] = [[q, b[16 + e * k:16 + e * k + e].hex()] for k, q in enumerate(lit)]
        return r
    def offs(tr):
        o = {}
        for s, h in snap().get('26/%d' % tr) or []:
            b = bytes.fromhex(h); o[s] = -b[4] if b[1] & 0x20 else b[4]
        return o
    def hold_turn(btn, k, n):
        f.press(btn); time.sleep(.12); f.turn(k, n); time.sleep(.12); f.press(btn, False); time.sleep(.25)
    bpm0 = bpm; f.press('SHIFT'); f.turn('SELECT', 62); time.sleep(.2); f.press('SHIFT', False); time.sleep(.1)
    bpm = G(0) | G(1) << 8; STEP = 15000 / bpm; U = STEP / 128; print('testing at', bpm, 'bpm')
    ask(0x0D, 25); time.sleep(.3); s0 = snap(); check('pattern 26 is empty', not [k for k in s0 if k.startswith('26/')])
    if not res[-1][1]: raise RuntimeError('pattern 26 in use')
    touched = True
    f.tap('P0.0'); time.sleep(.2); A = {k for t, u, c, k, v in play(1.2 * 16 * STEP / 1000) if u}
    f.tap('P1.4'); time.sleep(.2); B = {k for t, u, c, k, v in play(1.2 * 16 * STEP / 1000) if u} - A
    if len(A) != 1 or len(B) != 1: raise RuntimeError('notes %s %s' % (A, B))
    A, B = A.pop(), B.pop()
    print('T1 note', A, 'T2 note', B)
    def measure(name, units, step=4, per=1):
        n = play(3.3 * 16 * STEP / 1000); on = [(t, k) for t, u, c, k, v in n if u]; a = [t for t, k in on if k == A]
        want = step * STEP + units * U; errs = []; cnt = []
        for x, y in zip(a, a[1:]):
            h = [(t - x) * 1000 for t, k in on if k == B and x < t < y]; cnt.append(len(h))
            errs += [min((abs(q - want), q - want) for q in h)[1]] if h else [999]
        check(name, errs and max(map(abs, errs)) < 4 and set(cnt) == {per}, f'want {want:.1f} ms; errors ' + ' '.join('%+.1f' % e for e in errs) + f'; hits per loop {cnt}')
    measure('on the grid', 0)
    hold_turn('P1.4', 'K4', 32); check('+32 stored', offs(2) == {4: 32}, offs(2)); measure('+32', 32)
    hold_turn('P1.4', 'K4', 50); check('stops at +64', offs(2) == {4: 64}, offs(2)); measure('+64', 64)
    hold_turn('P1.4', 'K4', -127); check('stops at -64 (1 turn of -127)', offs(2) == {4: -63} or offs(2) == {4: -64}, offs(2)); measure('early', offs(2)[4])
    hold_turn('P1.4', 'K4', -offs(2)[4]); f.tap('P1.0'); time.sleep(.2); check('back to 0, step 1 added', offs(2) == {4: 0, 0: 0}, offs(2))
    hold_turn('ROW2', 'K4', -32); check('row shift -32 moves both', offs(2) == {0: -32, 4: -32}, offs(2))
    check('row button did not mute', G(0) | G(1) << 8 == bpm and w('solo_v') == 0)
    measure('row -32: step 5', -32, 4, 2)
    n = play(3.3 * 16 * STEP / 1000); on = [(t, k) for t, u, c, k, v in n if u]; a = [t for t, k in on if k == A]
    e = [min((abs((x - t) * 1000 - 32 * U), (x - t) * 1000 - 32 * U) for t, k in on if k == B)[1] for x in a[1:]]
    check('early across the loop end', e and max(map(abs, e)) < 4, 'errors ' + ' '.join('%+.1f' % q for q in e))
    f.press('SHIFT'); f.tap('REC'); f.press('SHIFT', False); time.sleep(.3); check('undo brings the row back', offs(2) == {0: 0, 4: 0}, offs(2))
    check('audition starts off', w('audition_on') == 0); f.press('P1.4'); time.sleep(.12)
    f.o.send(mido.Message('sysex', data=H + [0x20, 2, 4, 1, 1])); q = listen(.4); check('off: a velocity turn is silent', not q, q)
    f.press('P1.4', False); f.tap('SELECT'); time.sleep(.15); check('SELECT turns it on', w('audition_on') == 1); f.press('P1.4'); time.sleep(.12)
    f.o.send(mido.Message('sysex', data=H + [0x20, 2, 4, 1, 1])); q = listen(.5); f.press('P1.4', False)
    check('preview: one note on T2, ends after ~120 ms', len(q) == 2 and q[0][1] and not q[1][1] and q[0][3] == q[1][3] == B and 90 < (q[1][0] - q[0][0]) * 1000 < 150, [(u, c, k, v, round((t - q[0][0]) * 1000)) for t, u, c, k, v in q])
except Exception as e:
    check('script ran to the end', False, repr(e))
finally:
    try:
        f.release_all()
        if st()['playing']: f.tap('STOP'); time.sleep(.3)
        if w('audition_on'): f.tap('SELECT')
        if globals().get('touched'):
            s = snap()
            for tr in (1, 2):
                for x, _ in s.get('26/%d' % tr) or []: f.tap('P%d.%d' % (tr - 1, x)); time.sleep(.12)
            check('pattern 26 empty again', not [k for k in snap() if k.startswith('26/')])
        if 'cur' in globals() and cur is not None: ask(0x0D, cur)
        if 'bpm0' in globals():
            f.press('SHIFT'); f.turn('SELECT', bpm0 - (G(0) | G(1) << 8)) if bpm0 != (G(0) | G(1) << 8) else None; time.sleep(.2); f.press('SHIFT', False); check('tempo back', (G(0) | G(1) << 8) == bpm0)
        S = st(); check('no slow pass', S['loop'] < 8000, S); time.sleep(4)
    except Exception as e: check('clean up', False, repr(e))
    f.release_all(); f.close(); print('ALL OK' if ok_all else 'NOT ALL OK')
sys.exit(0 if ok_all else 1)
