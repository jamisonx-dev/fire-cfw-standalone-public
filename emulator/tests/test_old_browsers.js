// index.html uses nothing newer than the JavaScript of 2017 and plain WebAssembly, so old phones can run it.   node tests/test_old_browsers.js
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const sdk = process.env.EMSDK || path.join(__dirname, "../toolchain/emsdk"), up = path.join(sdk, "upstream");
const acorn = require(path.join(up, "emscripten/node_modules/acorn"));
let ok = 0, bad = 0; const check = (c, what) => { c ? ok++ : bad++; console.log((c ? "ok    " : "FAIL  ") + what); };
const html = fs.readFileSync(path.join(__dirname, "../index.html"), "utf8"), js = html.slice(html.indexOf("<script>") + 8, html.lastIndexOf("</script>"));
let e = null; try { acorn.parse(js, { ecmaVersion: 2017 }); } catch (x) { e = x; } check(!e, "the script is 2017 JavaScript " + (e ? e.message : ""));
const b64 = (js.match(/AGFzbQ[A-Za-z0-9+/=]+/) || [""])[0], wasm = path.join(__dirname, "../build/check.wasm"); fs.writeFileSync(wasm, Buffer.from(b64, "base64"));
e = null; try { execFileSync(path.join(up, "bin/wasm-opt"), ["--mvp-features", "--enable-mutable-globals", wasm, "-o", wasm + ".out"], { stdio: "pipe" }); } catch (x) { e = String(x.stderr || x).slice(0, 300); }
check(b64.length > 1000 && !e, "the firmware is plain WebAssembly, " + b64.length + " characters " + (e || ""));
const css = html.slice(html.indexOf("<style>"), html.indexOf("</style>")), late = css.match(/cqw|aspect-ratio|inset:|container-type|[ (:]max\(|[ (:]min\(|:has\(/g);
check(!late, "the style sheet has no late CSS " + (late || ""));
const api = js.match(/replaceChildren|structuredClone|\.replaceAll\(|\.at\(-/g); check(!api, "no late browser calls " + (api || ""));
console.log(ok + " ok, " + bad + " failed"); process.exit(bad ? 1 : 0);
