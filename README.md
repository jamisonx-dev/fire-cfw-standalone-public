# Akai Fire FLAME: A Custom Firmware Project

-*even better than what I wanted this thing to be in the first place* - 

**The Akai Fire is now a standalone sequencer/controller/control surface, and includes:**

- internal clock with clock out and external sync

- patterns, assignments, and settings saved internally to the device memory

- completely standalone. give it power and you are immediately at the sequencer, ready to go, no boot animations or waiting.

- you don't even need the fire controller anymore to use it: https://jamisonx-dev.github.io/fire-cfw-standalone-public/emulator/

*step sequencer with 32 tracks*

- 24 drum (single note and/or cc per step) and 8 melodic tracks (expands capability to 4 notes per step). 

- each individual sequencer track can be sent to any midi channel & note/cc by holding the MUTE button beside it and turning the encoders. 

- any sequencer track can be of any length from 1 to 128 steps, adjustable on the fly by pressing ALT+the desired last step for that row. tracks can stretch up to 8 pages in length if needed (use GRID + & - to move through pages)

- accents, probability, ratchets, step conditions: hold a step, then turn the knobs to adjust the likelihood that it will sound, ratcheting, and timing (knob 4, ±64/128 of a step, hold the pad then SHIFT for increments of 8). press the grey MODE while holding a pad for conditions, midi cc output, chords for melodic tracks, and gate length (knob 4, including TIE and SLIDE). accents can be adjusted by pressing SHIFT+step to cycle between strong, soft, and normal, or simply hold the pads down and adjust velocity via the select encoder.

- 4 independent view windows in the step sequencer via the grey MODE button, each with its own set of 4 mappable knobs

*melodic mode* 
(press NOTE) 
- the pads mimic the layout of bass guitar fretboard in standard tuning. the root note is set in chord mode's tiny piano display (see below). 
- turn the SHIFT+SELECT encoder to flip through midi channel it outputs on, turn SELECT encoder normally to flip through which of the 8 melodic tracks it is sending to.

*chord mode* 
(press NOTE twice)
- 8 chord pads on the bottom row play the chords, with a space above to save your own chords. 
- the root note, octave and inversions of the chords are shown/chosen via a tiny piano display in the 8 pads in upper lefthand corner. while holding SHIFT, these pads become the scale/mode selection
- the right half is taken up by four keyboards, each locked to the scale/mode/key. Each section (chords, keyboards 1, 2, 3, and 4) is able to be assigned its own midi channel via holding ALT and pressing whichever one you want to edit.
- holding SHIFT while pressing the chord pads now plays 7th chords

*drum mode* 
(press DRUM)
- 8 sixteen pad drum grids (four grids x 2 pages), each assignable to whatever midi channels and note ranges
- pressing the top MUTE button puts you into 16 levels, wherein the last pad you pressed is mapped to increasing velocities across its 4x4 pad grid. press again to get out. 
- mapping works the same as chord mode (ALT+press one of the associated pads)

- automatically assigns notes played to the next empty sequencer track if record is enabled (this includes incoming midi)

- 4 banks of the four encoder knobs for both drum and note/chord modes, assignable in the menu to whatever you want them to send

*quantization* 
(first menu option when you press BROWSE, and defaults to on)
- anything played on or into the device while recording will follow your choice here, but there is no after-the-fact quantization 
- turning quantize off records the unquantized timing of notes and chords  with precision of 1/128th of a step

*32 pattern slots* 
- freely variable length for each 
- scroll through the list with PAT+ & PAT-. if the sequencer is playing, it will switch patterns at the end of the bar, regardless of how many steps are left. hold SHIFT and press PAT + or - to copy your current pattern to a new one.

*performance mode* 
(press PERFORM)
- the left 32 pads represent each of the 32 tracks 
- each of the 32 pads on the right correspond to the 32 patterns. 
- mute/solo the tracks at as you please via the pads on the left, with timing options of immediately, on beat, or next bar available via the last MUTE button. 
- jump to any pattern (immediately with ALT or at the end of the bar) or string patterns together (hold PATTERN/SONG and press the pads you want to chain together, up to 16)
- send your chained patterns to song mode by pressing the SELECT encoder at the end

*song mode* 
(press PATTERN/SONG when under normal conditions, hold PATTERN/SONG if connected to a host)
- place however many patterns together along the top row, up to 16
- each of those is freely and easily switchable to another pattern via the two rows below it. 
- bottom left pad row controls how many bars a pattern plays for (up to 8)
- the pads along the bottom right are 8 save slots available for your songs. SHIFT+PATTERN/SONG turns song mode on and off

*fader mode*
(press PERFORM twice) 
- reimagines the pad grid as a near-endless display of horizontal faders that can be scrolled through with the SELECT encoder 
- 16-step resolution on the pads and full resolution on the 4 encoders, which match the faders displayed at all times 
- send cc values to whatever cc number and channel you tell them. 
- add as many as you please, recolor, etc

*universal control surface mode* 
(press DRUM twice) 
- provides an initially blank slate that allows easy mapping of each of the fire's 64 pads and 4 MUTE buttons to whatever midi signal, whatever value, toggle/momentary, up to 8 pages deep with 4 banks of mappable knobs + the select encoder on each and every page 
- choose between absolute and two kinds of relative for each encoder's behavior 
- there's enough mappable space here to be whatever you need it to be at a given time across however many things you need it to be for, and it saves automatically just like everything else. 
- now has a web editor to make it easier to map 🎉
https://jamisonx-dev.github.io/fire-cfw-standalone-public/page-editor/

*paint mode*
(BROWSER menu->PAINT mode)
- opens up to a canvas for you to paint, with 4 save slots (hold one of the MUTE buttons to save there)
- press SHIFT to bring up the colors, then pick one, release SHIFT, and paint pads
- change the colors of things in the main modes by pressing the appropriate mode button while in paint mode, picking a color, and pressing what you want to be that color

*host mode*
(press PATTERN/SONG while connected to a host)
- allows external programs to set up and interact with the fire however they wish through midi sysex
- runs alongside the FLAME firmware, allowing multiple independent sequencers to run simultaneously 
- designed to be invisible except when available for use 

*yadda yadda*

- this thing just went through a slight reorg, so forgive me if I've missed something here

- a second midi port for daw/hardware control through MCU/HUI and a third that's the original fire

- user's guide (auto-generated by Claude) 

- lots of info on the oled, plus a help/shortcuts section in the BROWSER menu

- good-quality, meaningful button LED/pad lighting all around

- easy installation and restore utilities, now for both Windows & Mac/Linux

- original Akai/FL firmware functionality available by holding BROWSER while plugging it in. The default boot mode for this can be adjusted in the menu.

Some possible defaults in here may be confusing, but everything to change stuff is in the menu and PAINT mode has been extended to allow you to get things looking right color-wise.

The device will show up to other things as FLAME. I tried to settle on a more esoteric name but eventually bowed to the immense weight of obviousness. I still have mixed feelings.



*Regarding my ORC project and its connection to this*

While both are standalone projects, the fire was initially decoded on its original firmware and used as a kind of screen/controller to interact with the ORC, a dedicated live instrument/ecosystem/problem-solver built for Linux that is designed to be used without a display. That complete decoding and handler for the original fire firmware is available in my profile here, as are a few other potentially useful resources along these lines. If you do make your own ORC device, the old behavior is available through host mode (press PATTERN/SONG while hooked to a host). It still feels like the prototype it is/was, but it allows the use of two sequencers in tandem plus a bunch of specific control modes for the chord engine,synths, etc.

**I am genuinely proud of this and I hope that other people will find it helpful in some way.**


Everything after this was generated by Claude. I may go in and make edits where needed, but it has otherwise not been touched by human hands.
------------------------------



## Try it without a Fire

The [FLAME emulator](https://jamisonx-dev.github.io/fire-cfw-standalone-public/emulator/) is a Fire in a web page, running
this firmware's own code (v0.52a): click the pads, buttons and knobs, and it plays simple sounds of its own. Use it to look
around before you flash, or if you have no Fire. Play it with the mouse, by touch, from your computer's keyboard or from a MIDI
controller, with your own keys if you like. You can put up to four on the page, playing in time, and save their patterns to a
file. **Get the offline copy** saves the whole emulator as one file that needs no internet. It cannot show how the pads feel, the exact light colours or the real chip's timing, and DAW
mode and host mode have nothing to talk to there. More in [emulator/README.md](emulator/README.md).

## Installing it

Download the zip from the [latest release](https://github.com/jamisonx-dev/fire-cfw-standalone-public/releases/latest)
and unzip it. Plug the Fire in with USB and close FL Studio or any other program using it. Then:

| On | Do |
|---|---|
| **Windows** | Double-click **`Install custom firmware.bat`**. The first time, Windows asks to allow a USB driver for the Fire's update mode: click Yes. (If it says "Windows protected your PC": More info, then Run anyway.) |
| **macOS** | Install dfu-util once (`brew install dfu-util`, from [Homebrew](https://brew.sh)). Then double-click **`Install custom firmware.command`** (the first time: right-click it, Open). Put the Fire into update mode by hand when it asks (below). |
| **Linux** | Install dfu-util once (`sudo apt install dfu-util` or your distro's package). Then run `sh "Install custom firmware.command"` in the unzipped folder. It asks for your password (dfu-util needs USB access). |

Before it writes anything, it backs up the Fire's whole memory and keeps Akai's original firmware as
`backups/ORIGINAL_Akai_firmware.bin`. **Restore original Akai firmware** (`.bat` / `.command`) puts that back.
Akai's bootloader is never written, so you can always get back in: unplug the Fire, hold **STEP + NOTE + DRUM +
PERFORM**, plug it back in (the Fire stays dark: that is update mode). On Windows and Linux the installer asks a
running Fire to switch to update mode by itself; on a Mac you do the button combo when it asks.

**Upgrading from an earlier version:** run Install again. It sees your saved patterns and asks: **K** keeps them (the
new firmware loads them), **F** erases them, **C** stops. Either way they are in the backup it just made.

The installer itself is unchanged since v0.39 (v0.39m, v0.47, v0.49, v0.49a, v0.49b, v0.49c, v0.50, v0.51, v0.51a, v0.51b and v0.52a swap the firmware file inside it; since v0.47 the zip
also holds `USER GUIDE.md`), except that since v0.50 the macOS / Linux script only ever talks to the Fire's own update-mode ID.
How it was tested for
v0.39 (2026-11-13, on the author's Fire, from that release's files):
- **Windows 10:** install keeping patterns (found the Fire by itself, as "FLAME" and as v0.29b's "ORC FW seq"); restore
  Akai's original (the chip read back byte for byte equal to the original); a fresh install on Akai's firmware (the
  firmware read back equal to the release file); restoring a backup.
- **Linux (Raspberry Pi OS):** install keeping patterns, restoring a backup, with another program using the Fire's port
  at the same time.
- **macOS: not tested** (no Mac here yet). It runs the same script as Linux; if you try it, please say how it went.
- **Upgrading v0.29b -> v0.39, keeping patterns:** a Fire holding patterns that v0.29b saved was updated to v0.29b and
  then to v0.39 with K. Read off the running Fire before and after, every step, pattern, track length and setting was
  identical (the two settings bytes v0.39 adds start at their defaults).

The scripts are in [`installer/`](installer/) if you want to read them first (plain text).

## Setting it up on a computer

The [FLAME editor](https://jamisonx-dev.github.io/fire-cfw-standalone-public/page-editor/) is a web page that sets up the Fire:
the 8 UNIVERSAL pages, and (since v0.51a) its tracks, knobs, faders, drum pads, chords, tempo and colours. Open it in Chrome or
Edge on a computer with the Fire plugged in; there is nothing to install. It can fill a block of pads at once, learn from other
MIDI gear, and back up and restore the settings and pages. More in [page-editor/README.md](page-editor/README.md).

## What's new in v0.52a (2027-01-01, since v0.51b)

This one is mostly for programs that talk to the Fire. If you play it by itself, little changes.

- **A computer can read and write whole patterns** (host command `17`). A pattern that is damaged or too big is refused and changes nothing, and
  **SHIFT + REC** on the Fire takes back one that was loaded.
- **Every host command now works on the Fire's third USB port too**, in and out of host mode. A program can use that port alone and
  leave the first one, with the sequencer's notes and clock, to your DAW.
- **The Shortcuts list** (BROWSER) was checked line by line against what the buttons do, and corrected.
- **Clearer screens:** SHIFT + PLAY says "clk on" / "clk off", and an empty UNIVERSAL page says how to fill it.
- **Gone:** host command `25`, a tuning tool nothing used.
- Patterns, songs, settings, pages and paintings carry over.

## What's new in v0.51b (2026-12-29, since v0.51a)

- **7th chords in CHORD mode:** hold **SHIFT** and tap a chord pad on the bottom row to play that chord with its 7th, taken from the
  scale you are in: C major gives Cmaj7, Dm7, Em7, Fmaj7, G7, Am7 and Bm7b5. You can let go of SHIFT while the chord sounds.
- **Clearing a chord slot now takes a hold:** SHIFT + a saved chord slot, held for 0.4 seconds. It was a tap, which is too easy to do
  by accident now that SHIFT is used on the row just below.
- **Fixed:** with an inversion on, major and minor chord pads could light up in the diminished colour.
- **One tap into host mode:** when software that announces itself as a host is connected (it sends `0E 01`; the ORC does),
  **tapping PATTERN/SONG** goes into host mode and tapping it again comes back. It used to take two presses. **Holding** it for 0.4
  seconds opens the song editor. The Fire also keeps its lights and screen until the host's first message, so nothing flashes in between.
- **With no such host connected, PATTERN/SONG works as before:** the song editor, then DAW mode or back.
- Patterns, songs, settings, pages and paintings carry over.

## What's new in v0.51a (2026-12-23, since v0.51)

- **Set the Fire up from a web page.** The [editor](https://jamisonx-dev.github.io/fire-cfw-standalone-public/page-editor/) used to
  map only the UNIVERSAL pages. Its new **Everything else** view changes the tracks (note or CC, channel, volume, colour,
  mute, choke), all three sets of knobs, the faders, the drum pad groups, key and scale, chords, tempo, swing, beat marks and
  colours, and sends them to the Fire. Only what you changed is sent, then read back and checked.
- **Back up and restore:** the editor saves those settings and the 8 pages to a file and can put them back. Patterns and
  songs are not in that file; the installer's backup has them.
- **Beat marks start off** on a new or erased Fire (BROWSER > Display, or the editor, turns them on). An upgraded Fire keeps
  the setting it has.
- For other software: host command `16` writes settings (hello version 12, in the user guide). `01`, `02`, `0A` and `0B`, which had
  done nothing since v0.36, are gone.
- Patterns, songs, settings, pages and paintings carry over.

## What's new in v0.51 (2026-12-23, since v0.50)

**The mode buttons are rearranged**, two views each (press again to flip; a button reopens the view you left):

| Button | First view | Again |
|---|---|---|
| **STEP** | the steps | track levels |
| **NOTE** | the keyboard | CHORD |
| **DRUM** | the drum groups | **UNIVERSAL** (was PERFORM twice) |
| **PERFORM** | **PERFORM mode**: mutes, solos and the pattern launcher (was PATTERN/SONG) | FADERS |
| **PATTERN/SONG** | the song editor | host mode or DAW mode, when one is connected; otherwise back to where you were |

- **SHIFT + DRUM** is tap tempo, and **holding PERFORM** is still FILL. In host or DAW mode, PATTERN/SONG comes back to the
  view you left.
- **Keep a chain as a song:** in PERFORM mode, push SELECT. It goes into the nearest empty song slot and never overwrites one.
- **Count-in:** with the sequencer stopped, **REC + PLAY** counts one bar (a big white square per beat, left to right), then
  records from step 1. **STOP + PLAY** counts the same bar, then just plays. The count is silent.
- **One list of 16 colours, and BROWSER > Paint colours everything:** press a mode button to choose what to colour (tracks,
  keyboard, CHORD, drum groups, UNIVERSAL pads, patterns, faders), SHIFT + a pad picks the colour, a tap applies it. The same
  colour again puts the default back. Free drawing and the 4 saved paintings are still there.
- Patterns, settings, pages and paintings carry over. A few colours moved to their nearest name in the one list (every 8th
  track is indigo now, was lavender; in paintings, peach becomes pink and brown becomes amber). If you go back to an older
  version, it can't read paintings saved by v0.51.
- Removed: the DAW page that the ORC (the author's Raspberry Pi rig) used to draw.

Every control: `USER GUIDE.md` in the zip, or [`fw/fireseq/USER_GUIDE.md`](fw/fireseq/USER_GUIDE.md).

## What's new in v0.50 (2026-12-23, since v0.49c)

The new controls are [Sunghyun23](https://github.com/Sunghyun23)'s work
([pull request 8](https://github.com/jamisonx-dev/fire-cfw-standalone-public/pull/8)). Thank you!

- **Step timing:** hold a lit step and turn **knob 4** to play it early or late, in 1/128ths of a step, up to half a step
  either way. Hold SHIFT as well for bigger jumps.
- **Row timing:** hold a row's mute button and turn knob 4 to move every hit of that track in this pattern together.
- **Audition:** push SELECT on the step grid to hear a step's note as you change it. Off at power-up.
- **Note Map:** BROWSER > Note Map sets the drum tracks' notes chromatically or in a major scale from a root you pick.
- **Moved controls:** a step's gate, TIE and SLIDE are on knob 4 of **page 2** (hold the step, KNOB MODE), and switching a
  track between notes and CC now needs **SHIFT** with the mute button and knob 4.
- Patterns and settings carry over as they are. Every control is in the
  [user guide](fw/fireseq/USER_GUIDE.md#step-editing-quick-reference).

## What's new in v0.49c (2026-12-14, since v0.49b)

- **STEP works in the song editor** ([issue 7](https://github.com/jamisonx-dev/fire-cfw-standalone-public/issues/7)):
  the song editor (PATTERN/SONG twice) counts as STEP mode, so pressing STEP there did nothing. Now STEP
  takes you to the steps, and STEP again opens the track levels, as from any other view.
- Nothing else changed. Patterns and settings carry over as they are.

## What's new in v0.49b (2026-12-12, since v0.49a)

- **Host mode** (BROWSER > Host mode; called "ORC mode" before) now speaks **Akai's own Fire protocol** on a
  **third USB port** named `FL STUDIO FIRE` (Linux: `FLAME FL STUDIO FIRE`; Windows 10: `MIDIIN3 (FLAME)` /
  `MIDIOUT3 (FLAME)`). Software written for a stock Fire can drive the pads, buttons, knobs, screen and lights, while
  **the Fire's own sequencer keeps playing underneath** on port 1. SHIFT + BROWSER comes back. Ports 1 and 2 are
  unchanged. FL Studio on port 3 has not been tried yet; **FL Studio mode** (BROWSER > Start as) still makes the whole
  Fire a stock one.
- **PERFORM, NOTE and STEP reopen the view you left them on.** PERFORM goes round FADERS -> UNIVERSAL -> the DAW page
  (when the host defined one), and another mode button leaves it. NOTE remembers NOTE or CHORD, and STEP remembers the
  steps or the track levels.
- **DAW mode:** PERFORM flips between the fader view and the button view.
- **NOTE mode:** SELECT picks the track again (M1-M8), and ALT + SELECT picks its MIDI channel (as in DRUM and CHORD).
- **CHORD mode:** the octave pads are cyan, brighter the further you went.
- Two button lights that flickered (some lights were written twice per repaint) are fixed.
- For anyone running the ORC (the author's Raspberry Pi rig): host mode's old SysEx presses (`22` / `23`) are gone, so
  the ORC needs its matching update (hello version 10).
- Patterns and settings carry over as they are.

## What's new in v0.49a (2026-12-11, since v0.49)

- **Holding is looking** ([issue 6](https://github.com/jamisonx-dev/fire-cfw-standalone-public/issues/6)): hold a
  mute button to see a track's channel / note, or a lit step to see its ratchet / chance / note, and let go without
  turning anything: nothing happens now. Before, letting go muted the track or erased the step. A row button or
  step held **0.4 s or longer** counts as a look; a quick tap still mutes / turns the step off, exactly as before.
  FADERS rows follow the same rule (a long hold no longer adds a fader or re-sends its level).
- Nothing else changed. Patterns and settings carry over as they are.

## What's new in v0.49 (2026-12-07, since v0.47; v0.48 was not released on its own)

- **REC records what you play** (NOTE and CHORD pads, and MIDI in): a recorded note sounds for as long as you held it,
  not one step. Gate, TIE and SLIDE now only shape steps you place by hand.
- **BROWSER > Quantize** (the first row, one switch for everything, drums included): **on** (out of the box) = a
  recorded note starts on its step, as before; **off** = it starts where you played it. It only affects what is being
  recorded; what is already in a pattern stays as it is.
- **UNIVERSAL** ([issue 5](https://github.com/jamisonx-dev/fire-cfw-standalone-public/issues/5)): two **relative** knob
  types for DAW lists and endless parameters (**rel 64+-** = 65 up / 63 down, and **rel 2s comp** = 1 up / 127 down);
  **SELECT** can be a knob of the page (ALT + turn SELECT to set it up); the **4 mute buttons** can be mapped like pads
  (ALT + press one); changing page shows the page number big.
- **CHORD mode** = 4 one-row keyboards again. **ALT + tap** a keyboard or a chord pad picks it and it stays picked after
  ALT is let go: SELECT = its channel, GRID = its octave, push SELECT = done. DRUM's ALT + tap a group works the same way.
- **SHIFT + DRUM = tap tempo** (DRUM pressed again does nothing for now).
- A melodic step now takes 11 bytes of step memory (8 before), a drum step 5 (4 before), so a full pattern holds a few
  fewer steps. Patterns and settings from v0.47 load unchanged.

Every control: `USER GUIDE.md` in the zip, or [`fw/fireseq/USER_GUIDE.md`](https://github.com/jamisonx-dev/fire-cfw-standalone-public/blob/main/fw/fireseq/USER_GUIDE.md).

## What's new in v0.47 (2026-12-02, since v0.39m)

- **Faster track moves:** hold STEP + turn SELECT = 4 tracks a click; hold STEP + push SELECT = jump between T1 and M1.
  STEP's 4 knob banks are now **track bookmarks** (T1 / T5 / M1 / M5 to start): KNOB MODE jumps there, and the bank
  remembers wherever you scroll to.
- **CHORD mode** (NOTE pressed again): left half = a piano (picks the root; SHIFT + piano = the scale), octave and
  inversion pads, 8 chord slots and a row of one-press chords from the scale; right half = two 2-row keyboards in the
  scale. Chords, keyboard 1 and keyboard 2 can each go to their own track / channel (the mute buttons pick which one
  SELECT and GRID change: 1 all, 2 chords, 3 keyboard 1, 4 keyboard 2).
- **4-note chords** in melodic steps and chord slots.
- **NOTE mode** = a bass-guitar layout from the key's root. SELECT changes the MIDI channel, ALT + SELECT the track.
- **PATTERN/SONG = the launcher:** tracks on the left (tap = mute, SHIFT = solo, ALT = choke groups), the 32 patterns
  on the right (tap = switch at the end of the bar, ALT = switch now and keep the position, hold PATTERN/SONG + tap
  patterns = a looping chain of up to 16). Mute button 1 = clear all mutes / solos and back, 2 = mute all and back.
- **8 songs** (PATTERN/SONG again = the song editor; its bottom pads 9-16 pick the song). Your old song is song 1.
- **DRUM mode:** 8 pad groups (GRID pages them); DRUM pressed again or SHIFT + DRUM = tap tempo.
- **Accent mode:** SHIFT + STEP.
- **Clear a track in this pattern:** hold its mute button + ALT (ALT blinks while you hold it; SHIFT + REC undoes it).
- **Pad velocity:** a setting (BROWSER > Playing) and a knob function, for pads that feel stiff.
- **FL Studio mode** (BROWSER > Start as): the Fire shows up as a stock FL Studio Fire, so FL's own script drives it.
- More free memory (RAM and flash), so the firmware has room to grow.
- Removed: the hold-NOTE key page and the NOTE layouts (CHORD mode does that now), the MPC remote page.

Every control: `USER GUIDE.md` in the zip, or [`fw/fireseq/USER_GUIDE.md`](https://github.com/jamisonx-dev/fire-cfw-standalone-public/blob/main/fw/fireseq/USER_GUIDE.md).

## What's new in v0.39m (2026-11-30)

- **REC records notes from outside** ([issue 3](https://github.com/jamisonx-dev/fire-cfw-standalone-public/issues/3)).
  Until now FLAME ignored every incoming note, so REC only recorded the Fire's own pads. Now, with REC on and the
  sequencer playing, notes arriving on `FLAME seq` (a keyboard, a pad controller, a DAW's MIDI track) are recorded at
  the nearest step, as if played on the pads:
  - a drum track already set to that note + channel gets it; out of the box T1-T16 are channel 10 with the usual GM drum
    notes, so a drum controller on channel 10 lands kick, snare, hats ... on their own tracks;
  - else the melodic track on that channel (M1-M8 = channels 1-8 by default) gets it as melody; notes played together
    become a chord (up to 3 notes);
  - else the first empty drum track takes that note and channel (the screen shows e.g. `rec>T5`).

  Velocity picks the level (soft / normal / accent). Nothing is echoed back, and the DAW port is never recorded.
  Details: USER_GUIDE, "MIDI". Settings and patterns from v0.39 load unchanged (the saved format did not change).
  Tested on the author's Fire by a script sending notes into the port (drums by note, a 3-note chord on one step,
  REC off = nothing recorded, undo); not yet with a hardware controller or a DAW by hand: reports welcome.

## What's new in v0.39 (since v0.29b)

- **New name: FLAME, and two USB MIDI ports.** `FLAME seq` is the sequencer (what "ORC FW seq" was); `FLAME DAW` is
  only for DAW mode. On Windows 10 they show as `FLAME` and `MIDIIN2 / MIDIOUT2 (FLAME)`.
- **DAW mode** (BROWSER > MCU/HUI/DAW): the Fire as a **Mackie Control** or **HUI** control surface for a DAW on a
  computer, no extra software: faders, mute / solo / arm / select for 8 tracks, transport, banking, the knobs as
  V-pots, track names on the screen. **Tested with REAPER (MCU). HUI has not been tried with Pro Tools or any HUI host
  yet**, and the other DAWs are untested: reports welcome.
- **PAINT mode** (BROWSER > Paint): paint the pads in 16 colours, save 4 paintings.
- **BROWSER > About**: the version, the build and the last crash on record, on one screen. A photo of it is the best
  bug report.
- **One second view per mode button:** STEP twice = track levels, NOTE twice = UNIVERSAL (a general MIDI controller
  with 8 pages, stored on the Fire), DRUM twice = the MPC remote, PERFORM twice = the DAW page (only with the ORC).
- A more detailed crash record and many fixes (USER_GUIDE).
- **Removed:** the light shows (PLASMA, SPARKLE ... and the rest), the Pi VU bars and the ORC pads page, to free
  memory for DAW mode.
- **Only with the ORC** (the author's Raspberry Pi rig): ORC mode and the DAW page. Without it they stay out of the way.

Every control: [`fw/fireseq/USER_GUIDE.md`](fw/fireseq/USER_GUIDE.md).

## Reporting a bug

[Open an issue](https://github.com/jamisonx-dev/fire-cfw-standalone-public/issues/new/choose) and pick **Bug report**.
The most useful thing is a phone photo of **BROWSER > About** (the first screen): it holds the version, the build and
the last crash. Then say what you were doing. Any language is fine.

**Start here:**

| Document | For |
|---|---|
| [`fw/fireseq/USER_GUIDE.md`](fw/fireseq/USER_GUIDE.md) | Playing the sequencer: every control |
| [`FIRE_HARDWARE_MAP.md`](FIRE_HARDWARE_MAP.md) | The Fire's chip, pins, buttons, LEDs, knobs, screen, boot process |
| [`fw/DEVELOPER.md`](fw/DEVELOPER.md) | Building, flashing, recovery, code layout, storage format, tests |
| [`fw/VELOCITY_NOTES.md`](fw/VELOCITY_NOTES.md) | The unsolved pad-velocity investigation: what was tried, best next leads |

## Status (2027-01-01, v0.52a)

- **This release: v0.52a** (`ORCBUILD=42c182fd`), built from this repo's source. The image is identical to the one
  running on the author's Fire since 2026-12-30 except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** patterns and settings byte for byte the same after the update; whole patterns written and read
  back exactly, also into the playing pattern; all host commands over the third port while the sequencer played.
- **Soak:** 1 hour with the sequencer playing and the controls pressed by a script (45 rounds, in and out of host mode): no crash, no
  restart, patterns and settings identical after it.
- **Not done:** the full run of deliberately broken builds (only the ones for this change), and an install with this version's zip (the
  installer's scripts are unchanged).

## Status (2026-12-29, v0.51b)

- **That release: v0.51b** (`ORCBUILD=937a9c3c`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** a 7th chord sends four notes and lets all four go; PATTERN/SONG tapped in and out of host
  mode and held for the song editor. Patterns, settings, UNIVERSAL pages and paintings carried over from v0.51a unchanged (674 steps).
- **Soak:** 1 hour with the sequencer playing and the controls pressed by a script (19 rounds: every mode, Paint, host mode
  tapped in and out): no crash, no restart, no misread, the Fire never dropped off USB, longest main-loop pass 3.9 ms.
  Everything stored on it read back identical after it.
- **Not tested for this release:** recording a 7th chord into a pattern on a real Fire; the installer on macOS; DAW mode with a
  DAW; FL Studio (or other Fire software) on the third port.

## Status (2026-12-23, v0.51a)

- **That release: v0.51a** (`ORCBUILD=dc91fbf4`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** patterns, settings, UNIVERSAL pages and paintings carried over from v0.51 unchanged (674
  steps). The editor's own code changed settings on it through a Raspberry Pi, read them back, and put them back; the Fire
  saved them by itself.
- **Soak:** 3 hours 20 minutes with the sequencer playing and the controls pressed by a script (67 rounds: every mode, Paint,
  host mode on and off, settings written from outside while playing): no crash, no restart, no misread, the Fire never dropped
  off USB. Everything stored on it read back identical after it.
- **In the emulator** (the same C code): every kind of setting the editor changes, kept through a restart, and a backup put onto
  a blank Fire; 4000 random settings writes without a crash.
- **Not tested for this release:** the editor's new view in Chrome with a Fire plugged into the computer (its code was run
  against a real Fire, its page against a simulated one); the installer on macOS; DAW mode with a DAW; FL Studio (or other Fire
  software) on the third port.

## Status (2026-12-23, v0.51)

- **That release: v0.51** (`ORCBUILD=cb2cf728`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire** (pressed by a script, read back off the Fire): every button's two views, colouring in
  Paint, both count-ins, the song editor and host mode in and out. Patterns, settings, UNIVERSAL pages and paintings carried
  over from v0.50 correctly (674 steps, 4 paintings).
- **Soak:** 8 hours with the sequencer playing and the controls pressed by a script (160 rounds: every mode, Paint,
  STOP + PLAY, host mode on and off): no crash, no restart, no misread, the Fire never dropped off USB, longest main-loop pass
  while playing 4.6 ms. Everything stored on it read back identical after it.
- **Normal, if you notice it:** when the pattern memory fills up, the Fire tidies it the next time it is stopped and doesn't
  respond for about a second. Earlier versions do this too.
- **Not tested for this release:** the four knobs turned by hand (the script turns them in software, and the code reading them
  was shortened); the installer on macOS; DAW mode with a DAW; FL Studio (or other Fire software) on the third port.

## Status (2026-12-23, v0.50)

- **That release: v0.50** (`ORCBUILD=a26f44c4`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** steps moved early and late, and a whole row moved, timed from the notes it sends:
  within 1 ms on a PC and 2.5 ms on a Raspberry Pi, one hit per loop, also across the loop's end; undo; audition; moved
  steps kept through a restart. Patterns and settings read back identical across the v0.49c -> v0.50 update (674 steps).
- **Soak:** 1 hour with the sequencer playing and the controls pressed by a script (every mode, step and row timing,
  audition, a host-mode round in each of 25 cycles): no crash, no misread, the Fire never dropped off USB, longest
  main-loop pass 4.0 ms. Every step read back identical after it.
- **Not tested for this release:** the author's installer run on macOS; DAW mode and moved steps while following an
  external clock, on the Fire itself (their test suites pass); FL Studio (or other Fire software) on the third port.

## Status (2026-12-14)

- **That release: v0.49c** (`ORCBUILD=5bf7afde`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** in the song editor, STEP goes to the steps and STEP again to the track levels (read
  back off the running Fire). Patterns and settings read back identical across the v0.49b -> v0.49c update.
- **Soak:** 1 hour with the sequencer playing and the controls pressed by a script (every mode), with the song-editor
  STEP check and a host-mode round in each of 17 cycles: no crash, no misread, the Fire never dropped off USB,
  longest main-loop pass 3.8 ms. Every step read back identical after it.
- **Not tested for this release:** the installer on macOS; FL Studio (or other Fire software) on the third port.

## Status (2026-12-13)

- **That release: v0.49b** (`ORCBUILD=56f82469`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** after the update the computer sees all three ports; host mode on and off, with
  presses arriving on port 3 as Akai's notes / CCs and none on port 1; the host's pad colours landing in the Fire's
  LED memory. Patterns read back identical across the v0.49a -> v0.49b update (670 steps).
- **Soak:** 1 hour with the sequencer playing and the controls pressed by a script (every mode), plus host mode
  switched on, used and switched off 18 times while the sequencer kept playing underneath (it kept sending its notes on
  port 1 every time): no crash, no misread, the Fire never dropped off USB, longest main-loop pass 3.9 ms. Every
  step read back identical after it.
- **Not tested for this release:** the installer on macOS; FL Studio (or other Fire software) on the new third port.

## Status (2026-12-11)

- **This release: v0.49a** (`ORCBUILD=94acfd82`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** a mute button held 0.7 s mutes nothing and a lit step held 0.7 s stays; held
  0.25 s, both still act as taps (pressed by a script through the Fire's own input code, read back off the Fire).
  Patterns and settings read back identical across the v0.49 -> v0.49a update (645 steps).
- **Soak:** 1 hour (on the same code, before only its version label changed) with its sequencer playing and the controls pressed by a script (every mode, plus the long
  holds): no crash, no misread, the Fire never dropped off USB, and the long holds changed nothing.
- **Not tested for this release:** the installer on macOS; holding by hand over a long session.

## Status (2026-12-07)

- **This release: v0.49** (`ORCBUILD=8ab696cc`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Checked on the author's Fire:** recorded notes play back as long as they were held (within 1 ms) with Quantize on,
  and start where they were played (within 1.5 ms, drums too) with it off; a mapped mute button and SELECT send what
  the page says. Patterns and settings read back identical across the v0.47 -> v0.48 -> v0.49 updates (645 steps).
- **Soaks** (its own sequencer playing, the controls pressed by a script): 4 hours on v0.48, 2 hours on v0.49: no
  crash, no misread, the Fire never dropped off USB.
- **Not tested for this release:** the installer on macOS; a direct v0.47 -> v0.49 update (each step in between was);
  recording by hand over a long session.

## Status (2026-12-03)

- **This release: v0.47** (`ORCBUILD=4c92c59c`), built from this repo's source. The image is identical to the one
  running on the author's Fire except for its build id, and every test suite passes on this repo's files.
- **Soaks** (its own sequencer playing, the controls pressed by a script): 10 hours on v0.46, 4 hours on v0.47: no
  crash, no misread, the Fire never dropped off USB. Patterns and settings read back identical across every update
  from v0.39 to v0.47 (the installer's **K** path itself was last run for v0.39).
- One flash misread was COUNTED (not a crash: the Fire ran on) on v0.45 while it was being played; none on v0.46 or
  v0.47. Why the flash sometimes returns a wrong bit is still not known.

## Status (2026-11-30)

- **This release: v0.39m** (`ORCBUILD=57461d1f`), built from this repo's source = v0.39 + recording notes from outside
  (above). The image is identical to the one running on the author's Fire except for its build id.

## Status (2026-11-13)

- **That release: v0.39** (`ORCBUILD=e22dc97f`), built from this repo's source. Since v0.29b: see "What's new".
- **Soak:** 4 hours on the author's Fire (its own sequencer playing, the author playing it by hand on and off): no crash,
  no misread, the Fire never dropped off USB; the longest single pass of its main loop was 4.0 ms.
- **Crash reports survive unplugging** (new in v0.39): the last crash is kept in flash, so BROWSER > About still shows it
  after a power-off.
- Crashes: two in hands-on use on 2026-11-11 (v0.33) were traced to one wrong bit read from the chip's own flash at
  the start of the LED interrupt. Since then the firmware counts such a misread instead of crashing on it, uses more
  flash wait states and spends less time in that interrupt; none has been seen since on the author's Fire (hours of
  hands-on play since 2026-11-12, plus the soak above).
  Why the flash returned a wrong bit is not known.

## Status (2026-10-24)

- **Running on the Fire: v0.29** (`ORCBUILD=a4aa41a0`). Since v0.17: the ORC surface (the ORC paints the pads, SysEx
  pad events), knob banks + BROWSER pages, multi-mute, track volume faders (STEP again), tap tempo (ALT + STEP), a pad
  release hold-off against double hits, an MPC1000 remote (DRUM again), MIDI clock as CIN 0xF packets (USB hosts that
  dropped it now pass it), and in v0.29: **32 tracks** (T17-T24), **CC tracks**, **undo / redo** (SHIFT + REC), a
  **roller / looper** (hold KNOB MODE + pads), **16 levels** in DRUM mode, and **knob banks per section** (STEP / NOTE /
  DRUM / MPC remote). Every control: `fw/fireseq/USER_GUIDE.md`; code + tests: `fw/DEVELOPER.md`.
- No crash since the v0.17e watchpoint build (the 2026-10-13 one stays open, USER_GUIDE "Crashes").

## Status (2026-10-14)

- **Running on the Fire: v0.17b** (`ORCBUILD=9e1e92d5`): the sequencer + the BROWSER menu, light shows on the pads
  (the ORC's shows ported, TRACKS, PI VU bars from the Pi's audio, scrolling TEXT), picture-style OLED screens, a SysEx
  host protocol (`F0 7D 'ORC' ...`, commands 00-07, USER_GUIDE), a crash recorder that restarts the Fire itself and
  names the build / stack state of a crash, and the 2026-10-13 review fixes (each measured on the Fire with
  `fw/fireseq/fire_live_test.py`).
- **One crash seen on v0.17 (2026-10-13 22:09), not found yet:** a smashed return address while the PI VU bars ran
  (USER_GUIDE "Crashes"). v0.17b adds stack canaries + stack/build data to the record so the next one names itself.
- v0.12-v0.14 (2026-10-07): review fixes, faders on PERFORM, 32 patterns with colours. History below.

## Status (2026-10-06)

- **Running on the Fire:** v0.8 = sequencer (v0.7 features: 16 tracks x 128 steps with per-track lengths, 8 patterns,
  song mode, accents, swing, ratchets, probability, per-track notes/channels, MIDI clock in and out,
  auto-save, all confirmed by the owner) + live play (below).
- **v0.8 flashed 2026-10-06, not yet played:** live play. NOTE = fourths keyboard; DRUM = four 4x4
  grids, each with its own channel + note map (chromatic / MPC), for the ORC, MPC1000, SP-404 etc.;
  REC records hits into the pattern. Fixed velocity 100, SHIFT = 127. Pad velocity still open (best route: ST-Link reading Akai's ADC store live, see `fw/VELOCITY_NOTES.md`).
- **v0.9 flashed 2026-10-06, not yet played:** 24 tracks = T1-T16 drum + M1-M8 melodic (a note per
  step); NOTE mode plays/records a melodic track; per-step gate.
- **v0.10 flashed 2026-10-06:** sparse step storage (RAM ~49 -> ~31 KB of 64), smaller saves,
  moving around no longer triggers saves. the owner's saves converted and verified byte for byte on the
  Fire. Timing under saves MEASURED 2026-10-07 (180 BPM, the owner editing): no difference from a
  no-save control run (2.1% vs 2.3% of notes > 2 ms off their neighbours = the Pi's Python noise).
- **v0.11 flashed 2026-10-07:** parameter locks, conditions (A:B, 1st, FILL on PERFORM), TIE / SLIDE,
  chords (+ chord recording); two step-knob pages (KNOB MODE); self-describing save records.
  The Fire's own v0.10 -> v0.11 conversion verified on a readback: identical except the one step
  the owner had since set to SLIDE (P3 T3 s1). the owner: "This is awesome".
- **Hardware fully mapped and measured**, except pad velocity, knob touch and two unexplained pins.
- **Akai's firmware** can be put back from the Pi in about a minute (`fire_flash.sh stock`), verified
  against a full backup of the chip.

## How we got here (2026-10-05 / 06)

1. Dumped the chip through ST's update mode (button combo) and backed it up twice.
2. Looked inside: the chip (STM32F401RC), the flash layout, Akai's fonts and boot logos, the boot
   check (just an end marker, no checksum).
3. Found Akai's "reboot to update mode" SysEx (0x72): from then on, everything was done remotely.
4. Emulated Akai's firmware to map the pins and capture the screen's start-up sequence.
5. Built firmwares step by step: boomerang (boot path) -> hello (USB MIDI) -> oled (screen) ->
   probe (mapped every button, pad, knob and LED with the owner's help) -> the sequencer.

## What's in this repo (and what isn't)

This repo holds **only our own work**: `fw/` (firmware
source, test and measurement scripts) and these docs. The author's working folder also has
things that are deliberately **not** published (`.gitignore` is an allow-list):

- `fire_flash_v0.21_a.bin`, `_b.bin`, `optbytes.bin`, `otp.bin`: backups of the stock chip.
  **Akai's copyrighted code.** Also on the Pi in `~/fire_fw/`.
- `patterns_backup_v03.bin`: the pattern area before the v0.4 format change.
- `fire_fonts_and_logos.png`: the graphics stored in Akai's firmware.
- `tools/`: the emulator and analysis scripts that run Akai's firmware.

The USB stack (TinyUSB, MIT) is not vendored: see `fw/DEVELOPER.md` for fetching it.
