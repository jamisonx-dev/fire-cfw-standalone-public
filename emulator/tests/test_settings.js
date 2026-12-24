// The page editor's settings decoder against the real firmware's live settings, changed by presses.   node tests/test_settings.js
const path = require("path"), fs = require("fs"), FlameCore = require(path.join(__dirname, "../build/core.js"));
const html = fs.readFileSync(path.join(__dirname, "../../page-editor/index.html"), "utf8");
const C = new Function(html.slice(html.indexOf("/* ==== CORE"), html.indexOf("/* ==== END CORE")) + "; return {decodeSettings};")();
const IN = { ALT: 64, STEP: 75, NOTE: 76, DRUM: 77, SHIFT: 79, ROW1: 87 }, PAD = (r, c) => { const n = r * 16 + c; return (7 - (n >> 3)) * 8 + n % 8; };
let ok = 0, bad = 0; const check = (c, what) => { c ? ok++ : bad++; console.log((c ? "ok    " : "FAIL  ") + what); };
(async () => {
  let wake = null, err = null;
  const m = await FlameCore({ emuPause: () => new Promise(r => wake = r), emuMidi: () => {}, emuReset: () => {} });
  m._emu_blank(); m.ccall("emu_boot", null, [], [], { async: true }).catch(e => err = e);
  const run = async ms => { const end = m._emu_now() + ms * 1000; while (m._emu_now() < end) { m._emu_until(Math.min(end, m._emu_now() + 20000)); const w = wake; wake = null; if (w) w(); await new Promise(r => setImmediate(r)); if (err) throw err; } };
  const down = async i => { m._emu_key(i, 1); await run(60); }, up = async i => { m._emu_key(i, 0); await run(60); }, tap = async i => { await down(i); await up(i); };
  const turn = async (k, d) => { for (let i = 0; i < Math.abs(d); i++) { m._emu_turn(k, Math.sign(d)); await run(40); } };
  const saved = () => {                                    // the newest settings record in the save area
    const a = Buffer.from(m.HEAPU8.slice(m._emu_flash_area(), m._emu_flash_area() + 131072)); let best = null, seq = -1;
    for (let o = 0; o + 32 < a.length; o += 256) if (a.readUInt32LE(o) === 0x3343524F && a.readUInt16LE(o + 4) === 0 && a.readUInt32LE(o + 16) === 0 && a.readUInt32LE(o + 8) > seq) { seq = a.readUInt32LE(o + 8); best = [...a.subarray(o + 32, o + 32 + a.readUInt16LE(o + 6))]; }
    return best; };
  const flat = (o, p = "", r = {}) => { for (const k in o) o[k] && typeof o[k] === "object" ? flat(o[k], p + k + ".", r) : r[p + k] = o[k]; return r; };
  let was, live = 0;                                       // live = where the settings are in memory: found once, by their saved copy
  const find = async () => { const want = Buffer.from(saved()), all = Buffer.from(m.HEAPU8), area = m._emu_flash_area(), at = [];
    for (let i = all.indexOf(want); i >= 0; i = all.indexOf(want, i + 1)) if (i < area || i >= area + 131072) at.push(i);
    await turn(0, 2); await run(200); live = at.find(i => !want.equals(Buffer.from(m.HEAPU8.slice(i, i + 920)))); if (!live) throw new Error("settings not found, copies: " + at); };
  const step = async (name, f, want) => { await f(); await run(300); const now = flat(C.decodeSettings([...m.HEAPU8.slice(live, live + 920)])); const d = Object.keys({ ...was, ...now }).filter(k => was && was[k] !== now[k]).map(k => `${k} ${was[k]}>${now[k]}`).join(", "); was = now; if (want) check(want.test(d), name + ": " + (d || "nothing changed")); };
  await run(500);
  await tap(IN.NOTE); await down(IN.ALT); await turn(4, 1); await up(IN.ALT); await tap(IN.STEP); await run(6000); await find(); await step("start", async () => {});
  await step("knob 1 turned 3", () => turn(0, 3), /^swing \d+>\d+$/);
  await step("NOTE, SELECT 2", async () => { await tap(IN.NOTE); await turn(4, 2); }, /note\.(track|channel)/);
  await step("NOTE, ALT + SELECT 3", async () => { await down(IN.ALT); await turn(4, 3); await up(IN.ALT); }, /note\.(track|channel)|tracks\.\d+\.channel/);
  await step("DRUM, ALT + pad in group 2, SELECT 4", async () => { await tap(IN.DRUM); await down(IN.ALT); await tap(PAD(1, 5)); await up(IN.ALT); await turn(4, 4); }, /^groups\.1\.channel 1>5$/);
  await step("ALT + knob 2 up 4", async () => { await down(IN.ALT); await turn(1, 4); await up(IN.ALT); }, /^groups\.1\.first 36>40$/);
  await step("STEP, row 1's mute button", async () => { await tap(IN.STEP); await tap(IN.ROW1); }, /^tracks\.\d+\.muted false>true$/);
  await step("hold a step, nothing else", async () => { await tap(PAD(0, 2)); }, /^$/);
  console.log(`${ok} ok, ${bad} failed`); process.exit(bad ? 1 : 0);
})().catch(e => { console.error("FAILED", e); process.exit(1); });
