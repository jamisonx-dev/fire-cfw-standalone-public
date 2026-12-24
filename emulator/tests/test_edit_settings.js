// The page editor's own code writing settings to the real firmware: every kind of setting, checked in the Fire's memory, in its
// save area, after a restart, and in what it plays.   node tests/test_edit_settings.js
const path = require("path"), fs = require("fs"), FlameCore = require(path.join(__dirname, "../build/core.js"));
const html = fs.readFileSync(path.join(__dirname, "../../page-editor/index.html"), "utf8");
const C = new Function(html.slice(html.indexOf("/* ==== CORE"), html.indexOf("/* ==== END CORE")) + "; return {decodeSettings,setSetting,canSet,FlameLink,makeBackup,parseFile,emptyPage};")();
let ok = 0, bad = 0; const check = (c, what) => { c ? ok++ : bad++; console.log((c ? "ok    " : "FAIL  ") + what); };
const at = (d, p) => p.split(".").reduce((o, k) => o[k], d);
async function fire(flash) {
  let wake = null, err = null, sx = null, link = null; const f = { notes: [] };
  const m = await FlameCore({ emuPause: () => new Promise(r => wake = r), emuReset: () => { err = new Error("restarted"); }, emuMidi: (us, cable, b) => {
    for (const x of cable ? [] : b) { if (x === 0xF0) sx = []; if (sx) { sx.push(x); if (x === 0xF7) { const d = sx; sx = null; link && link.receive(d); } } }
    if (!cable && b[0] >= 0x80 && b[0] < 0xF0) for (let i = 0; i + 2 < b.length; i += 3) f.notes.push([b[i], b[i + 1], b[i + 2]]); } });
  m._emu_blank(); if (flash) m.HEAPU8.set(flash, m._emu_flash_area());
  m.ccall("emu_boot", null, [], [], { async: true }).catch(e => err = e);
  f.run = async ms => { const end = m._emu_now() + ms * 1000; while (m._emu_now() < end) { m._emu_until(Math.min(end, m._emu_now() + 5000)); const w = wake; wake = null; if (w) w(); await new Promise(r => setImmediate(r)); if (err) throw err; } };
  let q = Promise.resolve();
  link = f.link = new C.FlameLink(b => {
    if (b[5] === 9) {                                      // the browser's memory has other addresses than the chip: answered here, everything else by the firmware
      const a = b.slice(6, 11).reduce((v, x, i) => v + x * 2 ** (7 * i), 0), w = new DataView(m.HEAPU8.buffer).getUint32(a, true);
      const r = [...b.slice(0, 11), ...[0, 1, 2, 3, 4].map(i => Math.floor(w / 2 ** (7 * i)) & 127), 0, 0xF7]; setImmediate(() => link.receive(r)); return; }
    for (let i = 0; i < b.length; i += 3) { const n = Math.min(3, b.length - i); m._emu_midi_in(i + 3 >= b.length ? 4 + n : 4, b[i], b[i + 1] ?? 0, b[i + 2] ?? 0); }
    q = q.then(() => f.run(10)); });
  f.tap = async i => { m._emu_key(i, 1); await f.run(60); m._emu_key(i, 0); await f.run(60); };
  f.flash = () => m.HEAPU8.slice(m._emu_flash_area(), m._emu_flash_area() + 131072);
  await f.run(500); return f;
}
(async () => {
  let f = await fire();
  const ver = await f.link.hello(); check(ver === 12, "hello says version " + ver);
  const was = await f.link.settings(null, ver); check(was.bytes.length === 920 && C.decodeSettings(was.bytes).tempo === 120, "the Fire says where its settings are: 920 bytes, 120 BPM");
  const edits = [["tempo", 187], ["swing", 61], ["clockOut", true], ["padVelocity", 77], ["key", "F#"], ["beatMarks.on", true], ["beatMarks.colour", "cyan"], ["beatMarks.every", "bar"], ["scale", "Blues"], ["note.track", "M5"], ["note.lowest", 40]];
  for (const i of [0, 15, 16, 23]) edits.push([`tracks.${i}.sends`, i % 2 ? "cc" : "note"], [`tracks.${i}.number`, 20 + i]);
  for (const i of [0, 15, 16, 23, 24, 31]) edits.push([`tracks.${i}.channel`, i % 16 + 1], [`tracks.${i}.volume`, i * 4], [`tracks.${i}.lockCc`, 74], [`tracks.${i}.choke`, i % 8 + 1], [`tracks.${i}.muted`, i > 0], [`tracks.${i}.colour`, i % 16]);
  for (const v of ["STEP", "NOTE", "DRUM"]) for (const k of [0, 6, 15]) edits.push([`knobs.${v}.${k}.does`, "cc"], [`knobs.${v}.${k}.cc`, 100 + k], [`knobs.${v}.${k}.channel`, k + 1], [`knobs.${v}.${k}.absolute`, true]);
  edits.push(["knobs.DRUM.3.does", "tempo"], ["knobs.NOTE.3.does", "pad velocity"], ["faders.2.cc", 0], ["faders.2.channel", 9], ["faders.2.colour", 15]);
  for (const g of [0, 3, 4, 7]) edits.push([`groups.${g}.channel`, 16 - g], [`groups.${g}.first`, 112 - g], [`groups.${g}.colour`, g]);
  for (const r of [0, 3]) edits.push([`keyboards.${r}.track`, "M" + (8 - r)], [`keyboards.${r}.octave`, r * 2]);
  edits.push(["slots.0", [48, 51, 55, 58]], ["slots.7", [0, 127]], ["patternColours.31", 12], ["partColours.9.colour", 3]);
  let b = was.bytes; for (const [p, v] of edits) b = C.setSetting(b, p, v);
  const holds = (bytes) => edits.filter(([p, v]) => JSON.stringify(at(C.decodeSettings(bytes), p)) !== JSON.stringify(v)).map(e => e.join("="));
  check(!holds(b).length, `${edits.length} edits read back as made ${holds(b)}`);
  const diff = (x, y) => x.flatMap((v, o) => y[o] !== v ? [[o, v]] : []);
  check(diff(b, was.bytes).every(([o]) => C.canSet(o)), "and touch only bytes the Fire lets a computer write");
  const r = await f.link.saveSettings(diff(b, was.bytes), ver);
  check(r.bad === 0 && !diff(b, r.bytes).length, `${diff(b, was.bytes).length} bytes written to the firmware, all 920 as wanted`);
  await f.run(8000);
  let g = await fire(f.flash()); const later = await g.link.settings(null, ver);
  check(!holds(later.bytes).length, "after a restart they are all still there: the Fire saved them by itself " + holds(later.bytes));
  g.notes.length = 0; await g.tap(66); await g.run(2500);
  check(g.notes.some(n => n[0] === 0x90 && n[1] === 20) && !g.notes.some(n => n[1] === 36), "T1 now plays note 20 on channel 1, not note 36: " + JSON.stringify(g.notes.filter(n => n[2]).slice(0, 2)));
  // refused bytes: the current pattern, a song slot, Autosave, past the end
  const t = await g.link.settings(null, ver); await g.link.saveSettings([], ver);
  for (const o of [2, 65, 262, 640, 920, 1000]) await g.link._where([0x16, o >> 7, o & 127, 0, 9]);
  const u = await g.link.settings(null, ver); check(!diff(u.bytes, t.bytes).length, "a write to the current pattern, a song, Autosave or past the end changes nothing");
  // a backup goes onto a blank Fire
  const file = C.parseFile(JSON.stringify(C.makeBackup(later, Array.from({ length: 8 }, C.emptyPage)))), h = await fire(), h0 = await h.link.settings(null, ver);
  const h1 = await h.link.saveSettings(diff(file.settings.bytes, h0.bytes), ver);
  check(h1.bad === 0 && !holds(h1.bytes).length, "a backup put on a blank Fire brings every setting back");
  let e = 0; for (const [p, v] of [["tempo", 301], ["tracks.0.channel", 17], ["tracks.0.number", 0], ["tracks.0.number", 1.5], ["tracks.24.number", 5], ["knobs.STEP.0.cc", 128], ["groups.0.first", 113], ["slots.0", [1, 2, 3, 4, 5]], ["scale", "x"], ["faders.remove", 16], ["nope", 1]]) try { C.setSetting(was.bytes, p, v); console.log("  accepted", p, v); } catch { e++; }
  check(e === 11, "wrong values are refused before anything is sent");
  let x = was.bytes; for (let i = 0; i < 16; i++) x = C.setSetting(x, "faders.add", 1); x = C.setSetting(x, "faders.remove", 0);
  check(C.decodeSettings(x).faders.length === 31 && C.decodeSettings(x).faders[0].channel === 2, "faders can be added up to 32 and removed");
  console.log(`${ok} ok, ${bad} failed`); process.exit(bad ? 1 : 0);
})().catch(e => { console.error("FAILED", e); process.exit(1); });
