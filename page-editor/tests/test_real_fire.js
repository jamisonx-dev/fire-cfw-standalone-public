/* node tests/test_real_fire.js   The editor's own transfer code against a REAL Fire. Uses page 8 only, and only if it is
   empty; clears it again. Compares the other pages before and after. */
const fs = require('fs'), path = require('path'), assert = require('assert'), { spawn } = require('child_process');
const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
const C = new Function(html.slice(html.indexOf('/* ==== CORE'), html.indexOf('/* ==== END CORE')) + '; return {encodePage,decodePage,emptyPage,FlameLink,sameBytes,PAD_TYPES,KNOB_TYPES};')();
const br = spawn('py', [path.join(__dirname, 'midi_bridge.py')], { stdio: ['pipe', 'pipe', 'inherit'] });
const l = new C.FlameLink(b => br.stdin.write(Buffer.from(b).toString('hex') + '\n'));
let buf = '', go; const ready = new Promise(r => go = r);
br.stdout.on('data', d => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { const s = buf.slice(0, i).trim(); buf = buf.slice(i + 1); s === 'ready' ? go() : l.receive([...Buffer.from(s, 'hex')]); } });
(async () => {
  await ready; console.log('hello', await l.hello());
  const all = async () => { const o = []; for (let i = 0; i < 8; i++) o.push(await l.read(i)); return o; };
  let t = Date.now(); const before = await all(); console.log('read 8 pages in', Date.now() - t, 'ms');
  before.forEach(C.decodePage); const empty = C.encodePage(C.emptyPage());
  assert(C.sameBytes(before[7], empty), 'page 8 is not empty: nothing was written');
  const p = { name: 'EDITOR', pads: [], knobs: [] };                       /* every pad type, colour, mute button and knob type */
  for (let i = 0; i < 68; i++) p.pads.push({ pad: i, layer: 0, type: C.PAD_TYPES[i % 6], channel: i % 16 + 1, number: i, on: 127 - i, off: i % 5, colour: i % 17 });
  for (let i = 0; i < 10; i++) p.pads.push({ pad: i * 6, layer: 1, type: 'note', channel: 16, number: 127, on: 1, off: 0, colour: 16 });
  for (let i = 0; i < 17; i++) p.knobs.push({ slot: i, type: C.KNOB_TYPES[i % 4], channel: i % 16 + 1, cc: i, start: i * 7 });
  const b = C.encodePage(p);
  try { t = Date.now(); await l.write(7, b); console.log('wrote + read back', b.length, 'bytes in', Date.now() - t, 'ms'); console.log('list agrees:', (await l.list()).pages[7].len === b.length); }
  finally { await l.write(7, empty); }
  const after = await all(); assert(before.every((x, i) => C.sameBytes(x, after[i]))); console.log('page 8 empty again, all 8 pages identical to before: OK');
})().catch(e => { console.error('FAILED', e.message); process.exitCode = 1; }).finally(() => br.stdin.end());
