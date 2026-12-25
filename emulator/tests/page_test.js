// The page's controls, in a browser: serve this folder, open index.html, then in the console:
//   await (0, eval)(await (await fetch("tests/page_test.js")).text())
// It ERASES what this browser has saved for the page, so it only runs on a copy served from this computer.
(async () => {
  if (!["localhost", "127.0.0.1"].includes(location.hostname)) return "REFUSED: this test erases saved patterns; run it on a local copy, not on " + location.hostname;
  const out = [], check = (c, w) => out.push((c ? "ok    " : "FAIL  ") + w), $ = i => document.getElementById(i), nap = ms => new Promise(r => setTimeout(r, ms));
  window.confirm = () => true; const F = () => rig[0];
  const key = (t, code, k = "") => (document.activeElement && document.activeElement !== document.body ? document.body : document.body).dispatchEvent(new KeyboardEvent(t, { code, key: k, bubbles: true, cancelable: true }));
  const tap = c => { key("keydown", c); key("keyup", c); };
  const ptr = (e, t, o = {}) => { const r = e.getBoundingClientRect(); e.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerId: 7, button: 0, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, ...o })); };
  const pad = (f, r, c) => f.els[(7 - ((r * 16 + c) >> 3)) * 8 + (r * 16 + c) % 8][0], K = (r, c) => +pad(F(), r, c).dataset.k, held = () => [...F().down.keys()].sort((a, b) => a - b).join();
  const btn = t => [...document.querySelectorAll("#kmode button")].find(b => b.dataset.m === t).click();
  if (rig.length > 1) while (rig.length > 1) rig[1].rm.click();
  for (const n of [2, 3, 4]) localStorage.removeItem("flame-emulator-flash-" + n);
  [...document.querySelectorAll(".name button")].find(b => b.textContent === "Erase everything").click(); await nap(700);
  // hiding the instructions and the setup controls
  const vis = q => !!document.querySelector(q).getClientRects().length, all = () => [".help", ".tag", ".setup", ".name", ".docs", "#hold", ".fire"].map(q => +vis(q)).join("");
  for (const i of ["showhelp", "showsetup"]) if ($(i).textContent.startsWith("Show")) $(i).click();
  check(all() === "1111111", "everything shows"); $("showhelp").click(); check(all() === "0011111" && $("showhelp").textContent === "Show instructions", "Hide instructions leaves the links and every control");
  $("teach").click(); $("showsetup").click(); check(all() === "0000111" && $("teach").getAttribute("aria-pressed") === "false", "Hide setup leaves the playing controls, and ends assigning"); check(localStorage.getItem("flame-emulator-showhelp") === "0", "remembered"); $("showhelp").click(); $("showsetup").click(); check(all() === "1111111", "and all back");
  // keyboard
  btn("padL"); key("keydown", "Digit1"); key("keydown", "Comma"); check(held() === [K(0, 0), K(3, 7)].sort((a, b) => a - b).join(), "keys 1 and , hold the corners of pads 1-8"); key("keyup", "Digit1"); key("keyup", "Comma"); check(held() === "", "and let go");
  key("keydown", "Tab"); key("keydown", "KeyQ"); check(held() === "" + K(1, 8), "after Tab, Q is row 2 pad 9");
  btn("btn"); check(held() === "", "changing what the keyboard plays lets go of held keys");
  key("keydown", "ShiftLeft"); key("keydown", "ShiftRight"); key("keyup", "ShiftLeft"); check(held() === "79", "both Shift keys down, one let go: SHIFT still held"); key("keyup", "ShiftRight"); check(held() === "", "and then not");
  let r0 = F().rot[1]; key("keydown", "Digit8"); key("keydown", "Digit8"); key("keyup", "Digit8"); check(Math.round((F().rot[1] - r0) / 5.6) === 2, "8 turns PAN right, repeating while held");
  // holding
  $("hold").click(); tap("KeyS"); check(held() === "75" && F().els[75][0].classList.contains("latch") && !$("letgo").disabled, "Hold next, then S: STEP stays held"); tap("KeyS"); check(held() === "", "S again lets it go");
  $("hold").click(); ptr(F().els[79][0], "pointerdown"); ptr(F().els[79][0], "pointerup"); $("hold").click(); ptr(F().els[64][0], "pointerdown"); check(held() === "64,79", "SHIFT and ALT both kept, by tapping"); $("letgo").click(); check(held() === "" && $("letgo").disabled, "Let go frees both");
  $("hold").click(); ptr(F().knobs[4], "pointerdown"); check(held() === "82", "SELECT can be kept pushed"); ptr(F().knobs[4], "pointerdown"); check(held() === "", "and let go");
  ptr(pad(F(), 0, 1), "pointerdown", { button: 2 }); check(held() === "" + K(0, 1), "right-click keeps a pad held"); ptr(pad(F(), 0, 1), "pointerdown", { button: 2 }); check(held() === "", "right-click again lets go");
  // sliding
  F().unit.scrollIntoView({ block: "center" }); await nap(100);
  const seen = new Set(), slide = async () => { seen.clear(); ptr(pad(F(), 3, 4), "pointerdown"); seen.add(held()); for (const c of [5, 6]) { const b = pad(F(), 3, c).getBoundingClientRect(); ptr(pad(F(), 3, 4), "pointermove", { clientX: b.x + b.width / 2, clientY: b.y + b.height / 2 }); seen.add(held()); } ptr(pad(F(), 3, 4), "pointerup"); return [...seen].join(" "); };
  $("slide").checked = false; let s = await slide(); check(s === "" + K(3, 4), "no sliding unless it is on: " + s); $("slide").checked = true; s = await slide(); check(s === [4, 5, 6].map(c => K(3, c)).join(" ") && held() === "", "sliding plays each pad in turn: " + s); $("slide").checked = false;
  // keys of your own
  $("teach").click(); ptr(pad(F(), 2, 3), "pointerdown"); tap("KeyJ"); $("teach").click(); key("keydown", "KeyJ"); check(held() === "" + K(2, 3), "J assigned to a pad"); key("keyup", "KeyJ");
  btn("padR"); $("teach").click(); ptr(pad(F(), 0, 0), "pointerdown"); tap("KeyL"); $("teach").click(); key("keydown", "KeyL"); check(held() === "" + K(0, 8), "a pad's key in pads mode follows the eight columns"); key("keyup", "KeyL"); btn("btn");
  // a pretend controller
  const inp = { id: "i", name: "Pretend", onmidimessage: null }, send = (...b) => inp.onmidimessage({ data: Uint8Array.from(b) }), sent = [], o = { id: "o", name: "Pretend out", send: b => sent.push([...b]) };
  Object.defineProperty(navigator, "requestMIDIAccess", { configurable: true, value: async () => ({ inputs: new Map([["i", inp]]), outputs: new Map([["o", o]]) }) });
  $("midi").click(); await nap(50); $("min").value = "all"; $("min").onchange(); check(!!inp.onmidimessage, "MIDI in: everything listens");
  const teach = (e, ...m) => { ptr(e, "pointerdown"); for (const x of m) send(...x); };
  $("teach").click(); teach(pad(F(), 1, 1), [0x99, 40, 90], [0x89, 40, 0]); teach(F().knobs[0], [0xB0, 20, 50], [0xB0, 20, 51], [0xB0, 20, 52], [0xB0, 20, 53]); teach(F().knobs[1], ...Array(4).fill([0xB0, 21, 65])); teach(F().knobs[2], ...Array(4).fill([0xB0, 22, 1])); teach(F().els[66][0], [0xB0, 64, 127]); $("teach").click();
  send(0x99, 40, 90); check(held() === "" + K(1, 1), "a MIDI note works the pad it was given"); send(0x99, 40, 0); check(held() === "", "note off lets go");
  const turned = (k, ...m) => { const a = F().rot[k]; for (const x of m) send(...x); return Math.round((F().rot[k] - a) / 5.6); };
  check(turned(0, [0xB0, 20, 54], [0xB0, 20, 58], [0xB0, 20, 56]) === 3, "a position knob goes on from where it was assigned: 53 to 54, 58, 56 = 3 steps right"); check(turned(1, [0xB0, 21, 66], [0xB0, 21, 63]) === 1, "a 64-centred step knob: +2, -1"); check(turned(2, [0xB0, 22, 127], [0xB0, 22, 126]) === -3, "a two's complement step knob: -1, -2");
  heard.length = 0; send(0xB0, 64, 127); send(0xB0, 64, 0); await nap(700); check(heard.some(h => h[2] === 36), "a pedal given PLAY starts the beat"); 
  $("mout").value = "o"; $("mout").onchange(); await nap(600); check(sent.some(b => b[0] === 0x99), "notes go out to the chosen MIDI output"); $("mout").value = ""; $("mout").onchange(); tap("Escape"); await nap(150);
  $("teach").click(); ptr(pad(F(), 1, 1), "pointerdown"); tap("Delete"); $("teach").click(); send(0x99, 40, 90); check(held() === "", "Delete forgets a control's MIDI"); send(0x89, 40, 0);
  $("teach").click(); $("unteach").click(); $("teach").click(); key("keydown", "KeyJ"); check(held() === "", "reset forgets the keys"); 
  // two Fires in time
  $("add").click(); await nap(900); const G = rig[1]; check(rig.length === 2 && G.n === 2, "a second Fire");
  heard.length = 0; tap("Space"); await nap(4300); tap("Escape"); await nap(200);
  // (Fire 1's first kick was switched off above, so Fire 2 has more: every kick of Fire 1 must have one of Fire 2 beside it)
  const of = n => heard.filter(h => h[4] === n && h[2] === 36).map(h => h[0]), a = of(1), b = of(2), late = a.map(t => Math.min(...b.map(x => Math.abs(x - t))));
  check(a.length >= 6 && b.length >= a.length && Math.max(...late) < 3, `in time: ${a.length} and ${b.length} kicks, at most ${Math.max(...late).toFixed(2)} ms apart`);
  await nap(300); heard.length = 0; await nap(700); check(!heard.length, "STOP stops both");
  $("link").click(); await nap(100); heard.length = 0; tap("Space"); await nap(1200); check(of(1).length && !of(2).length, "not in time with: the second stays stopped"); tap("Escape"); $("link").click();
  ptr(pad(G, 0, 0), "pointerdown"); ptr(pad(G, 0, 0), "pointerup"); key("keydown", "KeyN"); check(G.down.has(76) && !F().down.has(76), "the keyboard plays the Fire touched last"); key("keyup", "KeyN");
  // to a file and into the other Fire
  let blob = null; const mkurl = URL.createObjectURL, clk = HTMLAnchorElement.prototype.click; let file = ""; URL.createObjectURL = x => { blob = x; return mkurl.call(URL, x); }; HTMLAnchorElement.prototype.click = function () { file = this.download; };
  const lit = f => getComputedStyle(pad(f, 3, 9)).backgroundColor;
  F().flushSave(); G.flushSave(); F().plugIn(); G.plugIn(); await nap(1200);   // both freshly plugged in: the step view (STEP pressed again there would show the track levels)
  const dark = lit(G), before = lit(F()); ptr(pad(F(), 3, 9), "pointerdown"); await nap(60); ptr(pad(F(), 3, 9), "pointerup"); await nap(7000);
  check(lit(F()) !== before, `a pad pressed on Fire 1 lights: ${before} -> ${lit(F())}`); F().toFile(); const text = await blob.text(); G.fromFile(text); await nap(1200);
  check(/^fire-1-.*\.flame$/.test(file) && lit(G) !== dark, `${file}: the step made on Fire 1 is on Fire 2: ${dark} -> ${lit(G)}`);
  const was = lit(G); G.fromFile("{}"); G.fromFile('{"flameEmulator":1,"data":"***"}'); await nap(300); check(lit(G) === was && /not a file/.test($("msg").textContent), "a wrong file changes nothing");
  $("copy").click(); await nap(800); const page = await (await fetch(location.pathname)).text(); check(file === "flame-emulator.html" && await blob.text() === page, "the offline copy is the whole page, " + page.length + " characters");
  URL.createObjectURL = mkurl; HTMLAnchorElement.prototype.click = clk;
  G.rm.click(); check(rig.length === 1 && F().rm.hidden, "Remove leaves one"); $("add").click(); await nap(900); check(lit(rig[1]) === was, "adding it again brings its patterns back"); rig[1].rm.click();
  return out.join("\n") + `\n${out.filter(x => x[0] === "o").length} ok, ${out.filter(x => x[0] === "F").length} failed`;
})()
