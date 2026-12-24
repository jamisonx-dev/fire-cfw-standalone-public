/* A simulated Fire: answers hello, 09 (read a word: the build tag and a new Fire's settings), 16 (write settings, version 12) + host commands 10-15 as fw/fireseq/USER_GUIDE.md describes them. Not the real firmware. */
class FakeFire {
  constructor(o = {}) {
    this.version = o.version ?? 10; this.v049 = o.v049 ?? true; this.busyEvery = o.busyEvery ?? 0; this.dropAt = o.dropAt ?? -1; this.full = o.full ?? false;
    this.pages = Array.from({ length: 8 }, () => [1, 32, 32, 32, 32, 32, 32, 32, 32]); this.w = null; this.n = 0; this.log = [];
    this.mem = new Map(); this.put(0x0801EC98, [...`ORCBUILD=${o.build ?? 'cb2cf728'}`].map(x => x.charCodeAt(0)).concat(0)); this.put(0x2000BCB4, o.settings ?? FakeFire.blank());
  }
  put(at, b) { b.forEach((x, i) => this.mem.set(at + i, x)); }
  static blank() {                                                  /* 120 BPM, swing 50, the 16 starting faders, all else 0 = default */
    const b = Array(920).fill(0); b[0] = 120; b[3] = 50; b[127] = 1; b[128] = 16;
    for (let i = 0; i < 32; i++) { b[129 + i] = 7; b[161 + i] = i % 16 + 1; b[193 + i] = i % 16; b[225 + i] = 100; }
    return b;
  }
  static ok(b, v049) {
    if (b.length < 9 || (b.length - 9) % 6 || b[0] !== 1 || b.some(x => x < 0 || x > 127) || b.slice(1, 9).some(x => x < 32 || x > 126)) return false;
    const seen = new Set();
    for (let o = 9; o < b.length; o += 6) {
      const e = b.slice(o, o + 6); let k;
      if (e[0] < 64 || (v049 && e[0] >= 81 && e[0] <= 84)) { if (e[1] >> 1 > 16 || e[2] >> 4 < 1 || e[2] >> 4 > 6) return false; k = e[0] * 2 + (e[1] & 1); }
      else if (e[0] < (v049 ? 81 : 80)) { if (e[1] < 1 || e[1] > (v049 ? 4 : 2) || e[2] > 15 || e[5]) return false; k = 1000 + e[0]; }
      else return false;
      if (seen.has(k)) return false; seen.add(k);
    }
    return true;
  }
  handle(m) {                                                      /* one SysEx in -> the answer, or null */
    const H = [0xF0, 0x7D, 0x4F, 0x52, 0x43]; if (!H.every((x, i) => m[i] === x) || m[m.length - 1] !== 0xF7) return null;
    if (m.length > 40 || m.slice(1, -1).some(x => x > 127)) throw new Error('bad frame sent to the Fire: ' + m.length);
    const c = m[5], a = m.slice(6, -1), j = (h, l) => h << 7 | l, s = n => [n >> 7 & 127, n & 127], out = (...d) => [...H, c, ...d, 0xF7];
    this.log.push(c); if (++this.n === this.dropAt) return null;
    const ack = (r, p = this.w ? this.w.p : 127) => out(r, p, ...s(this.w ? this.w.b.length : 0));
    const used = this.pages.reduce((t, p) => t + p.length, 0);
    if (c === 0) return out(this.version);
    if (c === 9) {
      const at = a.reduce((v, x, i) => v + x * 2 ** (7 * i), 0);
      if (a.length !== 5 || at % 4 || !((at >= 0x08000000 && at < 0x08020000) || (at >= 0x20000000 && at < 0x20010000))) return null;   /* as ctl_peek_ok */
      const w = [0, 1, 2, 3].reduce((v, i) => v + (this.mem.get(at + i) ?? 0) * 2 ** (8 * i), 0);
      return out(...a, ...[0, 1, 2, 3, 4].map(i => Math.floor(w / 2 ** (7 * i)) & 127), 0);
    }
    if (c === 0x16 && this.version >= 12) {                          /* as ctl_host_parse + ctl_set_ok: always answers where the settings are */
      if (a.length) {
        const o = j(a[0], a[1]), d = a.slice(2); if (d.length < 2 || d.length > 28 || d.length % 2) return null;
        for (let i = 0; i < d.length; i += 2) { const q = o + i / 2; if (q < 920 && !(q === 2 || (q >= 64 && q < 97) || (q >= 257 && q < 271) || (q >= 639 && q < 868)) && !this.stuck) this.mem.set(0x2000BCB4 + q, d[i] << 7 | d[i + 1]); }
      }
      return out(...[0x2000BCB4, 920].flatMap(v => [0, 1, 2, 3, 4].map(i => Math.floor(v / 2 ** (7 * i)) & 127)));
    }
    if (c === 0x14) return out(8, ...s(4096), ...s(used), this.w ? this.w.p : 127, 0, 0, ...this.pages.flatMap(p => [...s(p.length), ...s(p.reduce((x, y) => x + y, 0) & 0x3FFF), ...p.slice(1, 9)]));
    if (c === 0x13) { const p = this.pages[a[0]], o = j(a[1], a[2]); return out(0, a[0], ...s(p.length), a[1], a[2], ...p.slice(o, o + 24)); }
    if (this.busyEvery && this.n % this.busyEvery === 0) return ack(2, a[0] > 7 || c !== 0x10 ? undefined : a[0]);
    if (this.full) return ack(7, c === 0x10 ? a[0] : undefined);
    if (c === 0x10) { const len = j(a[1], a[2]); this.w = null; if (len < 9 || (len - 9) % 6) return ack(1, a[0]); if (used - this.pages[a[0]].length + len > 4096) return ack(6, a[0]); this.w = { p: a[0], len, b: [] }; return ack(0); }
    if (!this.w) return ack(3);
    if (c === 0x11) { const d = a.slice(2), left = this.w.len - this.w.b.length; if (j(a[0], a[1]) !== this.w.b.length) return ack(3); if (d.length !== Math.min(24, left)) return ack(1); this.w.b.push(...d); return ack(0); }
    if (c === 0x12) {
      const w = this.w; if (w.b.length !== w.len) return ack(3); if ((w.b.reduce((x, y) => x + y, 0) & 0x3FFF) !== j(a[0], a[1])) return ack(4);
      if (!FakeFire.ok(w.b, this.v049)) return ack(5); this.pages[w.p] = w.b; const r = ack(0); this.w = null; return r;
    }
    return null;
  }
}
/* a stand-in for the browser's MIDI: a FLAME with three ports (Windows names) and one other controller */
function fakeMidi(fire) {
  const port = (id, name, type) => { const p = new EventTarget(); return Object.assign(p, { id, name, type, state: 'connected', open: async () => p, set onmidimessage(f) { if (p._f) p.removeEventListener('midimessage', p._f); p._f = f; if (f) p.addEventListener('midimessage', f); } }); };
  const emit = (p, d) => p.dispatchEvent(Object.assign(new Event('midimessage'), { data: Uint8Array.from(d) }));
  const ins = [['i1', 'FLAME'], ['i2', 'MIDIIN2 (FLAME)'], ['i3', 'MIDIIN3 (FLAME)'], ['i4', 'Other keys']].map(([i, n]) => port(i, n, 'input'));
  for (const p of ins) Object.defineProperty(p, 'onmidimessage', { set(f) { if (p._f) p.removeEventListener('midimessage', p._f); p._f = f; if (f) p.addEventListener('midimessage', f); } });
  const outs = [['o2', 'MIDIOUT2 (FLAME)'], ['o3', 'MIDIOUT3 (FLAME)'], ['o1', 'FLAME']].map(([i, n]) => port(i, n, 'output'));
  outs[2].send = m => { const r = fire.handle([...m]); if (r) setTimeout(() => emit(ins[0], r), 0); };
  outs[0].send = outs[1].send = () => { throw new Error('wrote to the wrong port'); };
  const access = { inputs: new Map(ins.map(p => [p.id, p])), outputs: new Map(outs.map(p => [p.id, p])), onstatechange: null };
  return { access, play: d => emit(ins[0], d), other: d => emit(ins[3], d),
    unplug() { [ins[0], outs[2]].forEach(p => { p.state = 'disconnected'; access.onstatechange?.({ port: p }); }); },
    replug() { [ins[0], outs[2]].forEach(p => { p.state = 'connected'; access.onstatechange?.({ port: p }); }); } };
}
if (typeof module !== 'undefined') module.exports = { FakeFire };
