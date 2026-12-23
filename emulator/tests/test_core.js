// The compiled firmware without a page: pads, screen, note timing, saving, restart.   node tests/test_core.js
const path = require("path"), fs = require("fs");
const FlameCore = require(path.join(__dirname, "../build/core.js"));
let ok = 0, bad = 0;
const check = (c, what) => { c ? ok++ : bad++; console.log((c ? "ok    " : "FAIL  ") + what); };
async function fire(flash, held = []) {
  const f = { midi: [], reset: null };
  let wake = null;
  const m = f.m = await FlameCore({
    emuPause: () => new Promise(r => wake = r),
    emuMidi: (us, cable, b) => f.midi.push({ us, cable, b: [...b] }),
    emuReset: dfu => { f.reset = { dfu }; } });
  m._emu_blank();
  if (flash) m.HEAPU8.set(flash, m._emu_flash_area());
  held.forEach(i => m._emu_key(i, 1));
  m.ccall("emu_boot", null, [], [], { async: true }).catch(e => { f.err = e; });
  f.run = async ms => {
    const end = m._emu_now() + ms * 1000;
    while (m._emu_now() < end && !f.reset) {
      m._emu_until(Math.min(end, m._emu_now() + 20000));
      const w = wake; wake = null; if (w) w();
      await new Promise(r => setImmediate(r));
      if (f.err) throw f.err;
    }
  };
  f.tap = async (i, ms = 60) => { m._emu_key(i, 1); await f.run(ms); m._emu_key(i, 0); await f.run(60); };
  f.led = i => m.HEAPU8[m._emu_leds() + i];
  f.pad = (r, c) => [0, 1, 2].map(j => f.led(((3 - r) * 6 + 5 - ((3 * c + j) >> 3)) * 8 + (3 * c + j) % 8));
  f.screen = () => { const p = m._emu_screen(), out = []; for (let y = 0; y < 64; y += 2) { let s = ""; for (let x = 0; x < 128; x++) {
    const a = m.HEAPU8[p + (y >> 3) * 128 + x] >> (y & 7) & 1, b = m.HEAPU8[p + (y >> 3) * 128 + x] >> (y + 1 & 7) & 1; s += " ▀▄█"[a + 2 * b]; } out.push(s.trimEnd()); } return out.join("\n"); };
  f.flash = () => m.HEAPU8.slice(m._emu_flash_area(), m._emu_flash_area() + 131072);
  f.notes = () => f.midi.flatMap(e => { const o = []; for (let i = 0; i + 2 < e.b.length + 0 && (e.b[i] & 0x80) && e.b[i] < 0xF0; i += 3) o.push({ us: e.us, s: e.b[i], n: e.b[i + 1], v: e.b[i + 2] }); return o; });
  return f;
}
const PAD = (r, c) => { const n = r * 16 + c; return (7 - (n >> 3)) * 8 + n % 8; };
const PLAY = 66, STOP = 67, STEP = 75, NOTE = 76, DRUM = 77, PERF = 78, SHIFT = 79, BROWSER = 83, SELECT = 82;
(async () => {
  let f = await fire();
  await f.run(500);
  console.log(f.screen());
  check(f.screen().trim().length > 50, "the screen shows something after power-on");
  // a blank Fire has a demo beat on T1-T3 (kick 1 5 9 13, snare 5 13, hats every other step). T1's step 3 is free.
  const dark = f.pad(0, 2).join();
  await f.tap(PAD(0, 2));
  check(f.pad(0, 2).join() !== dark, "a tapped step lights: " + dark + " -> " + f.pad(0, 2));
  await f.tap(PAD(0, 2));
  check(f.pad(0, 2).join() === dark, "tapped again it goes out");
  f.midi.length = 0;
  await f.tap(PLAY);
  await f.run(7700);
  const on = f.notes().filter(e => e.s === 0x99 && e.v), k = on.filter(e => e.n === 36);
  const d = k.slice(1).map((e, i) => e.us - k[i].us);
  check(k.length === 16 && on.filter(e => e.n === 38).length === 8, k.length + " kicks and " + on.filter(e => e.n === 38).length + " snares in 4 bars");
  check(d.every(x => Math.abs(x - 500000) <= 500), "kicks a beat apart at 120 BPM within 0.5 ms: " + Math.min(...d) + "-" + Math.max(...d) + " us");
  await f.tap(STOP);
  await f.tap(PAD(3, 5));
  await f.run(6000);
  check(f.m._emu_saves() > 0, "autosave wrote to flash");
  const flash = f.flash();
  let g = await fire(flash);
  await g.run(500);
  check(g.pad(3, 5).join() !== g.pad(3, 6).join(), "a step added before unplugging is still there: " + g.pad(3, 5) + " (its neighbour " + g.pad(3, 6) + ")");
  const seen = new Set();
  for (const [n, b] of [["STEP", STEP], ["NOTE", NOTE], ["CHORD", NOTE], ["DRUM", DRUM], ["UNIVERSAL", DRUM], ["PERFORM", PERF], ["FADERS", PERF], ["BROWSER", BROWSER]]) {
    await g.tap(b); await g.run(300);
    const s = g.screen(); seen.add(s);
    if (process.argv.includes("-v")) console.log("==== " + n + "\n" + s);
  }
  check(seen.size === 8, "8 views, 8 different screens (" + seen.size + ")");
  let h = await fire(null, [BROWSER]);          // BROWSER held at plug-in = FL Studio mode
  h.m._emu_key(BROWSER, 1); await h.run(500); h.m._emu_key(BROWSER, 0); await h.run(100); h.midi.length = 0;
  await h.tap(PAD(0, 0));
  check(h.midi.some(e => e.b[0] === 0x90 && e.b[1] === 54), "FL Studio mode: the top left pad is Akai's note 54");
  let t = Date.now(); await g.run(10000); t = Date.now() - t;
  check(t < 3000, "10 s of Fire takes " + t + " ms of computer time");
  console.log(ok + " ok, " + bad + " failed");
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error("CRASH", e); process.exit(2); });
