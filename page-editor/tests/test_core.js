/* node tests/test_core.js [vectors.json]   Tests the editor's core against the simulated Fire; with a file name it also
   writes random pages + their bytes there, for check_orc.py (the ORC's encoder) and check_uni.c (the firmware's checker). */
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
const core = html.slice(html.indexOf('/* ==== CORE'), html.indexOf('/* ==== END CORE'));
const C = new Function(core + '; return {encodePage,decodePage,parseFile,fillPlan,FlameLink,FireError,PageError,noteName,parseNote,pageSum,emptyPage,PAD_TYPES,KNOB_TYPES,MAX_LEN,needs049,decodeSettings,setSetting,canSet,makeBackup,BUILDS};')();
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
  await T('the settings are read, and backed up to a file that opens again', async () => {
    const b = FakeFire.blank(); b[0] = 0x2C; b[1] = 1; b[919] = 200;     /* 300 BPM: both bytes, and a last byte over 127 */
    const f = new FakeFire({ settings: b }), l = link(f), r = await l.settings();
    assert.deepEqual(r, { version: 'v0.51', build: 'cb2cf728', bytes: b }); assert(f.log.every(c => c === 9), 'only reads');
    const page = C.decodePage(C.encodePage(rndPage(40))), pages = Array.from({ length: 8 }, () => page), d = C.parseFile(JSON.stringify(C.makeBackup(r, pages)));
    assert.deepEqual(d.settings.bytes, b); assert.equal(d.settings.data.tempo, 300); assert.deepEqual(d.pages.map(p => p[1]), pages);
    const bad = C.makeBackup(r, pages); bad.settings.raw = bad.settings.raw.slice(2); assert.throws(() => C.parseFile(JSON.stringify(bad)), C.PageError);
  });
  await T('an unknown build is refused before its memory is read', async () => { const f = new FakeFire({ build: '12345678' }); await fails(link(f).settings(), /does not know/); assert.equal(f.log.length, C.BUILDS.length * 5); });
  await T('changed settings are written, read back and compared; the rest is left alone', async () => {
    const f = new FakeFire({ version: 12, build: '12345678' }), l = link(f), was = await l.settings(null, 12); let b = was.bytes;
    for (const [p, v] of [['tempo', 299], ['tracks.31.colour', 7], ['tracks.20.volume', 3], ['slots.7', [60, 64, 67, 71]]]) b = C.setSetting(b, p, v);
    const want = b.flatMap((v, o) => v !== was.bytes[o] ? [[o, v]] : []), r = await l.saveSettings([...want, [2, 9], [640, 9]], 12);
    assert.equal(r.bad, 0); assert.deepEqual(r.bytes, b); assert.equal(C.decodeSettings(r.bytes).tempo, 299); assert.deepEqual(C.decodeSettings(r.bytes).slots[7], [60, 64, 67, 71]);
    f.stuck = true; assert.equal((await l.saveSettings([[0, 100]], 12)).bad, 1);
  });
  await T('a new Fire\'s settings are its defaults', () => {
    const d = C.decodeSettings(FakeFire.blank()), t = n => d.tracks.find(x => x.name === n);
    assert.equal(d.tracks.map(x => x.name).join(' ').slice(-31), 'T23 T24 M1 M2 M3 M4 M5 M6 M7 M8'.slice(-31)); assert.equal(d.tracks.length, 32);
    assert.deepEqual([t('T1').number, t('T16').number, t('T17').number, t('T1').channel, t('T17').channel, t('M8').channel, t('T1').volume], [36, 63, 60, 10, 10, 8, 127]);
    assert.deepEqual(d.knobs.STEP.map(k => k.cc ?? k.does), ['swing', 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]); assert.deepEqual(d.knobs.DRUM, d.knobs.STEP);
    assert.deepEqual(d.groups.map(g => g.channel), [10, 1, 2, 3, 4, 5, 6, 7]); assert.equal(d.key + ' ' + d.scale, 'C Major');
    assert.deepEqual(d.keyboards.map(k => k.track + ' ' + k.octave), ['M2 5', 'M3 4', 'M4 3', 'M5 2']); assert.equal(d.faders.length, 16);
    assert.equal(C.decodeSettings(FakeFire.blank().slice(0, 868)).partColours, null);
    for (const x of [[], Array(920).fill(0), Array(920).fill(255)]) assert.throws(() => C.decodeSettings(x), C.PageError);
  });
  if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(vec.map(p => ({ page: p, bytes: C.encodePage(p) }))));
  console.log(`${n} OK`); if (n !== 12) process.exit(1);
})().catch(e => { console.error('FAILED', e); process.exit(1); });
