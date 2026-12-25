# FLAME emulator

The FLAME firmware for the Akai Fire, running in a web page. `index.html` is one file: open it in any current browser,
nothing to install, or use it at https://jamisonx-dev.github.io/fire-cfw-standalone-public/emulator/ . It is the firmware's own C code, not a copy of its behaviour.

- `src/emu.c`, `src/shim/`: stand-ins for the hardware (lights, buttons, knobs, screen, flash, clock, USB MIDI).
- `src/page.html`: the clickable Fire and its simple sounds.
- `build.py`: compiles the firmware's files, unchanged, and writes `index.html`. `py build.py [path to fw/fireseq]`
- `tests/test_core.js`: `node tests/test_core.js` (after a build).

- `tests/test_old_browsers.js`: `index.html` holds nothing newer than 2017 JavaScript and plain WebAssembly, for old phones.
- `tests/bench_press.js`: how long a press takes to sound, on a slowed-down browser.
- `tests/page_test.js`: the page's controls, run in a browser (how is in its first lines).

On the page: play it by mouse, touch, computer keyboard (buttons, or 8 columns of pads at a time) or a MIDI controller; give any
control your own key or MIDI control; keep buttons held; up to four Fires, in time with the first; save and open a Fire's memory
as a `.flame` file; full screen; hide the instructions and the
setup controls; and **Get the offline copy**, the whole page as one file for a phone or computer without
internet (open it with Chrome or Firefox).

Building needs Emscripten (free): `emsdk` in `toolchain/emsdk`, or set `EMSDK`.

Not emulated: how pads feel, exact light colours, timing and crashes of the real chip, the DAW and host mode ports.
