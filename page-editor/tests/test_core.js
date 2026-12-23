/* node tests/test_core.js [vectors.json]   Tests the editor's core against the simulated Fire; with a file name it also
   writes random pages + their bytes there, for check_orc.py (the ORC's encoder) and check_uni.c (the firmware's checker). */
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
const core = html.slice(html.indexOf('/* ==== CORE'), html.indexOf('/* ==== END CORE'));
const C = new Function(core + '; return {encodePage,decodePage,parseFile,fillPlan,FlameLink,FireError,PageError,noteName,parseNote,pageSum,emptyPage,PAD_TYPES,KNOB_TYPES,MAX_LEN,needs049};')();
const { FakeFire } = require('./fake_fire.js');
let seed = 7; const rnd = n => (seed = (seed * 1103515245 + 12345) & 0x7fffffff, Math.floor(seed / 65536) % n);
let n = 0; const T = async (name, f) => { await f(); n++; console.log('ok ', name); };
const rndPage = fillp => {
  const p = { name: 'ABCdef 1'.slice(0, rnd(9)).trimEnd(), pads: [], knobs: [] };
  for (let i = 0; i < 68; i++) for (let l = 0; l < 2; l++) if (rnd(100) < fillp) p.pads.push({ pad: i, layer: l, type: C.PAD_TYPES[rnd(6)], channel: rnd(16) + 1, number: rnd(128), on: rnd(128), off: rnd(128), colour: rnd(17) });
  for (let s = 0; s < 17; s++) if (rnd(100) < fillp) p.knobs.push({ slot: s, type: C.KNOB_TYPES[rnd(4)], channel: rnd(16) + 1, cc: rnd(128), start: rnd(128) });
  return p;
};
const link = f => { const l = new C.FlameLink(m => { const r = f.handle(m); if (r) setImmediate(() => l.receive(r)); }, { reply: 60, begin: 60, busy: 300, wait: 1 }); return l; };
const fails = async (p, re) => { let e = null; try { await p; } catch (x) { e = x; } assert(e, 'should have failed'); assert.match(e.message, re); };
(async () => {
  const vec = Array.from({ length: 300 }, (_, i) => rndPage([0, 5, 40, 100][i % 4]));
  await T('300 random pages survive encode + decode', () => vec.forEach(p => { const b = C.encodePage(p); assert.deepEqual(C.decodePage(b), p); assert(FakeFire.ok(b, true)); }));
  await T('a full page is the firmware\'s maximum, 927 bytes', () => { assert.equal(C.encodePage(rndPage(100)).length, 927); assert.equal(C.MAX_LEN, 927); });
  await T('bad pages are refused', () => {
    const pad = o => ({ pads: [{ pad: 0, type: 'note', ...o }] });
    for (const p of [null, [], pad({ pad: 68 }), pad({ channel: 0 }), pad({ channel: 17 }), pad({ number: 128 }), pad({ number: '5' }), pad({ on: 1.5 }), pad({ type: 'x' }), pad({ colour: 17 }), { name: 'TOO LONG 9' }, { name: '\u00e9' }, { pads: [{ pad: 1, type: 'pc' }, { pad: 1, type: 'pc' }] }, { knobs: [{ slot: 17, type: 'cc' }] }]) assert.throws(() => C.encodePage(p), C.PageError);
    for (const t of ['x', '{}', '[]', 'null', '{"pages":[{"slot":9}]}', '{"pages":[{"slot":1},{"slot":1}]}']) assert.throws(() => C.parseFile(t), C.PageError, t);
  });
  await T('note names match the Fire (C4 = 60)', () => { assert.equal(C.noteName(60), 'C4'); for (let i = 0; i < 128; i++) assert.equal(C.parseNote(C.noteName(i)), i); assert.equal(C.parseNote('Eb3'), 51); assert.equal(C.parseNote('H2'), null); assert.equal(C.parseNote('128'), null); });
  await T('the MPC1000 example opens', () => { const r = C.parseFile(fs.readFileSync(path.join(__dirname, '../maps/mpc1000.json'), 'utf8')); assert.equal(r.pages[0][1].name, 'MPC1000'); assert.equal(r.pages[0][1].pads.length, 55); });
  await T('fill: counting, scales, limits', () => {
    const block = [48, 49, 32, 33];
    assert.deepEqual(C.fillPlan(block, { start: 36, step: 1, order: 'bottom' }).items, [[48, 36], [49, 37], [32, 38], [33, 39]]);
    assert.deepEqual(C.fillPlan(block, { start: 20, step: 2, order: 'top' }).items, [[32, 20], [33, 22], [48, 24], [49, 26]]);
    const oct = new Map(C.fillPlan([...Array(32).keys()].map(i => i + 32), { start: 36, scale: 'Major', row: 'octave', order: 'bottom' }).items);
    assert.equal(oct.get(48), 36); assert.equal(oct.get(50), 40); assert.equal(oct.get(55), 48); assert.equal(oct.get(32), 48);
    assert.equal(C.fillPlan([0, 1, 2], { start: 126, step: 1, order: 'top' }).skipped, 1);
  });
  await T('write + read back, with "busy" answers', async () => { const f = new FakeFire({ busyEvery: 5 }), l = link(f); assert.equal(await l.hello(), 10); const b = C.encodePage(rndPage(100)); await l.write(3, b); assert.deepEqual(await l.read(3), b); assert.equal((await l.list()).pages[3].sum, C.pageSum(b)); });
  await T('two transfers at once do not mix', async () => { const f = new FakeFire(), l = link(f), a = C.encodePage(rndPage(50)), b = C.encodePage(rndPage(50)); await Promise.all([l.write(0, a), l.write(1, b)]); assert.deepEqual(f.pages[0], a); assert.deepEqual(f.pages[1], b); });
  await T('failures are reported and leave the old page alone', async () => {
    const b = C.encodePage(rndPage(100)), old = [1, 32, 32, 32, 32, 32, 32, 32, 32];
    let f = new FakeFire({ dropAt: 5 }); await fails(link(f).write(0, b), /stopped answering/); assert.deepEqual(f.pages[0], old);
    f = new FakeFire({ v049: false }); await fails(link(f).write(0, b), /invalid/); assert.deepEqual(f.pages[0], old); assert(C.needs049(C.decodePage(b)));
    f = new FakeFire({ full: true }); await fails(link(f).write(0, b), /STOP/);
    f = new FakeFire({ busyEvery: 1 }); await fails(link(f).write(0, b), /busy/);
    f = new FakeFire(); const l = link(f); for (let i = 0; i < 4; i++) await l.write(i, b); await fails(l.write(4, b), /no room/);
  });
  if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(vec.map(p => ({ page: p, bytes: C.encodePage(p) }))));
  console.log(`${n} OK`); if (n !== 9) process.exit(1);
})().catch(e => { console.error('FAILED', e); process.exit(1); });
