# FLAME emulator

The FLAME firmware for the Akai Fire, running in a web page. `index.html` is one file: open it in any current browser,
nothing to install, or use it at https://jamisonx-dev.github.io/fire-cfw-standalone-public/emulator/ . It is the firmware's own C code, not a copy of its behaviour.

- `src/emu.c`, `src/shim/`: stand-ins for the hardware (lights, buttons, knobs, screen, flash, clock, USB MIDI).
- `src/page.html`: the clickable Fire and its simple sounds.
- `build.py`: compiles the firmware's files, unchanged, and writes `index.html`. `py build.py [path to fw/fireseq]`
- `tests/test_core.js`: `node tests/test_core.js` (after a build).

Building needs Emscripten (free): `emsdk` in `toolchain/emsdk`, or set `EMSDK`.

Not emulated: how pads feel, exact light colours, timing and crashes of the real chip, the DAW and host mode ports.
