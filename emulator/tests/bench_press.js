// How long a press takes to sound, on a phone-sized page with the computer slowed down.
//   node tests/bench_press.js [page.html] [slowdown, 6] [fires, 1]       (its own headless Chrome or Edge with an empty profile)
const { spawn } = require("child_process"), fs = require("fs"), os = require("os"), path = require("path"), url = require("url");
const page = path.resolve(process.argv[2] || path.join(__dirname, "../index.html")), slow = +(process.argv[3] || 6), nf = +(process.argv[4] || 1);
const exe = [process.env.CHROME, "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "/usr/bin/chromium", "/usr/bin/google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"].find(p => p && fs.existsSync(p));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "flame-bench-")), nap = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const p = spawn(exe, ["--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + dir, "--autoplay-policy=no-user-gesture-required", "--mute-audio", "--no-first-run", "about:blank"], { stdio: "ignore" });
  try {
    const pf = path.join(dir, "DevToolsActivePort"); for (let i = 0; i < 100 && !fs.existsSync(pf); i++) await nap(100); await nap(200);
    const port = fs.readFileSync(pf, "utf8").split("\n")[0], t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === "page");
    const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    let id = 0; const wait = new Map(); ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m); wait.delete(m.id); } };
    const cmd = (method, params = {}) => new Promise(r => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
    const js = async x => { const r = (await cmd("Runtime.evaluate", { expression: x, awaitPromise: true, returnByValue: true })).result; if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value; };
    await cmd("Emulation.setDeviceMetricsOverride", { width: 800, height: 360, deviceScaleFactor: 2, mobile: true }); await cmd("Emulation.setTouchEmulationEnabled", { enabled: true });
    await cmd("Page.navigate", { url: url.pathToFileURL(page).href }); await nap(1500);
    for (let i = 1; i < nf; i++) { await js(`document.getElementById("add").click()`); await nap(500); }
    await js(`document.getElementById("full").click(); (() => { const f = rig[0]; window.B = { down: [], note: [] };
      document.addEventListener("pointerdown", e => B.down.push(e.timeStamp), true);
      const push = heard.push.bind(heard); heard.push = h => { if (h[1] === 1 && h[4] === 1) B.note.push([performance.now(), h[0]]); return push(h); }; })()`);
    const at = i => js(`(() => { const r = rig[0].els[${i}][0].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`);
    const tap = async (i, ms = 60) => { const [x, y] = await at(i); await cmd("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] }); await nap(ms); await cmd("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); };
    await tap(66); await nap(300); await tap(76); await nap(500);                 // PLAY, then NOTE
    await cmd("Emulation.setCPUThrottlingRate", { rate: slow }); await nap(500); await js(`B.down.length = B.note.length = 0`);
    const n = 40; await cmd("Performance.enable"); const met = async () => Object.fromEntries((await cmd("Performance.getMetrics")).result.metrics.map(m => [m.name, m.value])), m0 = await met();
    for (let i = 0; i < n; i++) { await tap([0, 1, 2, 3, 9, 10, 11][i % 7]); await nap(90 + 37 * i % 60); }
    await nap(400); const m1 = await met(), B = await js("B"), q = (a, p) => a.sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))];
    const lat = B.down.map(d => { const x = B.note.find(y => y[0] >= d); return x && x[0] - d < 400 ? [x[0] - d, Math.max(x[0], x[1] + 5) - d] : null; }).filter(Boolean);
    const f = a => `half under ${q(a, .5).toFixed(0)}, 90% under ${q(a, .9).toFixed(0)}, worst ${q(a, 1).toFixed(0)} ms`, dt = m1.Timestamp - m0.Timestamp;
    console.log(`${path.basename(path.dirname(page))}/${path.basename(page)} x${slow}, ${nf} Fire(s): ${lat.length}/${n} presses sounded\n  press to the firmware's note: ${f(lat.map(x => x[0]))}\n  press to its sound:           ${f(lat.map(x => x[1]))}`);
    console.log(`  busy ${(100 * (m1.TaskDuration - m0.TaskDuration) / dt).toFixed(0)} %: script ${(100 * (m1.ScriptDuration - m0.ScriptDuration) / dt).toFixed(0)}, style ${(100 * (m1.RecalcStyleDuration - m0.RecalcStyleDuration) / dt).toFixed(0)}, layout ${(100 * (m1.LayoutDuration - m0.LayoutDuration) / dt).toFixed(0)}`);
    await cmd("Browser.close");
  } finally { p.kill(); await nap(500); try { fs.rmSync(dir, { recursive: true, force: true }); } catch (e) {} }
})().catch(e => { console.error("FAILED", e); process.exit(1); });
