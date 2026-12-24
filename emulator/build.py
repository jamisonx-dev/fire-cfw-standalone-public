"""Build the FLAME emulator: the firmware's own C files, unchanged, compiled for the browser.
    py build.py [path to fw/fireseq]      -> index.html (one file, works offline)"""
import glob, hashlib, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
near = [os.path.join(HERE, "..", *d, "fw", "fireseq") for d in ((), ("fire_firmware",))]
FW = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else next((d for d in near if os.path.isdir(d)), near[0]))
EMSDK = os.environ.get("EMSDK", os.path.join(HERE, "toolchain", "emsdk"))
OUT = os.path.join(HERE, "build")
os.makedirs(OUT, exist_ok=True)
rd = lambda p: open(p, encoding="utf-8").read()
# the firmware's own source list, minus the files that ARE the hardware
make = rd(os.path.join(FW, "Makefile"))
src = re.search(r"^SRC := (.*?)\\$", make, re.M).group(1).split()
HW = {"usb_descriptors.c", "token.c", "fire_hw.c", "oled.c", "store_hw.c"}
assert HW <= set(src), "the firmware's file list changed: " + str(HW - set(src))
# the same build id the firmware's Makefile computes
hs = sorted(f for f in os.listdir(FW) if f.endswith(".h"))
blob = b"".join(open(os.path.join(FW, f), "rb").read() for f in src + hs + ["fire_app.ld"]).replace(b"\r", b"")
bid = hashlib.md5(blob).hexdigest()[:8]
main = rd(os.path.join(FW, "main.c"))
# register constants: 0, except the "switched on / ready" bits main.c waits for
names = sorted(set(re.findall(r"\b(?:RCC|SCB|MPU|CoreDebug|FLASH|PWR|USB_OTG|TIM|DWT)_[A-Z][A-Za-z0-9_]*", main)) - {"USB_OTG_FS"})
one = {"RCC_CR_HSEON", "RCC_CR_HSERDY", "RCC_CR_PLLON", "RCC_CR_PLLRDY"}
open(os.path.join(OUT, "regs_gen.h"), "w").write("".join(f"#define {n} {int(n in one)}u\n" for n in names))
env = dict(os.environ, EM_CONFIG=os.path.join(EMSDK, ".emscripten"))
emcc = [sys.executable, os.path.join(EMSDK, "upstream", "emscripten", "emcc.py")]
# char and enum sizes as on the ARM chip, so saved data has the same layout
C = [*emcc, "-O2", "-std=gnu17", "-funsigned-char", "-fshort-enums", "-Dmain=fw_main", f"-DBUILD_ID=0x{bid}u", f'-DBUILD_ID_STR="{bid}"',
     "-I" + os.path.join(HERE, "src", "shim"), "-I" + OUT, "-I" + FW, "-Wall", "-Wno-unused-function", "-Wno-unknown-attributes"]
# plain WebAssembly, for browsers from about 2018 on (old phones): newer instructions are turned into old ones
OLD = ["-sWASM_BIGINT=0", "-sMIN_CHROME_VERSION=85", "-sMIN_FIREFOX_VERSION=79", "-sMIN_SAFARI_VERSION=150000",
       "-sBINARYEN_EXTRA_PASSES=--signext-lowering,--llvm-memory-copy-fill-lowering,--llvm-nontrapping-fptoint-lowering"]
objs, jobs = [], []
for f in [os.path.join(FW, s) for s in src if s not in HW] + [os.path.join(HERE, "src", "emu.c")]:
    o = os.path.join(OUT, os.path.basename(f)[:-2] + ".o")
    objs.append(o)
    jobs.append(subprocess.Popen(C + ["-c", f, "-o", o], env=env))
if any([j.wait() for j in jobs]):
    sys.exit("compile failed")
js = os.path.join(OUT, "core.js")
subprocess.check_call([*emcc, "-O2", *objs, "-o", js, "-sMODULARIZE=1", "-sEXPORT_NAME=FlameCore", "-sSINGLE_FILE=1", "-sSINGLE_FILE_BINARY_ENCODE=0", *OLD, "-sASYNCIFY=1",
    "-sASYNCIFY_ONLY=fw_main,emu_pass,emu_boot", "-sASYNCIFY_STACK_SIZE=65536", "-sSTACK_SIZE=1048576", "-sENVIRONMENT=web,node", "-sEXPORTED_RUNTIME_METHODS=HEAPU8,ccall",
    "-sFILESYSTEM=0", "-sALLOW_MEMORY_GROWTH=0"], env=env)
ver = re.search(r'#define FW_VERSION "([^"]+)"', main).group(1)
page = os.path.join(HERE, "src", "page.html")
if os.path.exists(page):
    html = rd(page).replace("@@VERSION@@", ver).replace("@@BUILD@@", bid)
    # the page's own script and the core, rewritten in the JavaScript of 2017
    head, own = html.split("<script>/*@@CORE@@*/</script>\n<script>")
    own, tail = own.rsplit("</script>", 1)
    whole, small = os.path.join(OUT, "page.js"), os.path.join(OUT, "page.old.js")
    open(whole, "w", encoding="utf-8", newline="\n").write(rd(js) + "\n" + own)
    tool = os.path.join(EMSDK, "upstream", "emscripten", "node_modules", "google-closure-compiler", "cli.js")
    node = next(iter(sorted(glob.glob(os.path.join(EMSDK, "node", "*", "bin", "node*")))), "node")
    subprocess.check_call([node, tool, "--compilation_level", "SIMPLE", "--language_in", "UNSTABLE", "--language_out", "ECMASCRIPT_2017",
        "--warning_level", "QUIET", "--strict_mode_input", "false", "--js", whole, "--js_output_file", small])
    html = head + "<script>" + rd(small).replace("</script", "<\\/script") + "</script>" + tail
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
print("ok", ver, bid, os.path.getsize(js), "bytes")
