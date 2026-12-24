# FLAME editor

Set up an Akai Fire running FLAME from a computer: its 8 UNIVERSAL pages (v0.31 or newer; mute buttons, SELECT and relative
knobs need v0.49) and its other settings. It is one web page with nothing to install.

**Use it in Chrome or Edge on a computer.** Firefox and Safari can't connect it to the Fire.
Either open https://jamisonx-dev.github.io/fire-cfw-standalone-public/page-editor/ or download `index.html` and open it.

1. Plug in the Fire, press **Connect to the Fire** and allow MIDI devices.
2. Click a pad, knob, SELECT or mute button (or drag across a block of pads) and choose what it sends.
3. Press **Send page to Fire**. The editor writes the page, reads it back and compares.
4. On the Fire, press DRUM twice (v0.50 and older: tap PERFORM until the screen says **Univ**); GRID < > changes page.

- **Fill the selection** sets up a whole block at once: CCs or notes counting up, a scale, program changes.
- **Learn from other gear**: select pads or knobs, then move controls on another MIDI device; they are taken in order.
- **Everything else** is the Fire's other settings: tracks, knobs, faders, drum pads, chords, tempo and colours. Change what you
  like and press **Send changes to the Fire**: only the changes are sent, and they are read back and checked. This needs FLAME
  v0.51a or newer; on v0.49 to v0.51 the settings can be read but not changed.
- **Back up the Fire to a file** saves those settings and the 8 pages, not the patterns or songs. **Open a backup** brings
  them back, ready to send.
- **Save page** / **Open file** share a page as a `.json` file. `maps/` has an example (Akai MPC1000).

If it doesn't find the Fire, close any DAW or other program using it.

Checked on Windows 10 with Chrome and FLAME v0.49c. Not yet tried on macOS or Linux.

Tests: `node tests/test_core.js` (a simulated Fire); `node tests/test_real_fire.js` (Windows, a real one: uses page 8, only
if it is empty; needs Python with `mido` and `python-rtmidi`); `py tests/serve_fake.py` (the page with a simulated Fire).
