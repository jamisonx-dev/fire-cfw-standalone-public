# FLAME (Akai Fire custom firmware): user guide

Custom firmware that turns the Akai Fire into a **standalone step sequencer**. It keeps its own time,
lights itself and sends MIDI notes over USB to whatever it's plugged into (a computer, a USB host, the
ORC). Since v0.36 it is called **FLAME**; it has **three USB MIDI ports** (two up to v0.49a):

| Port | Linux / macOS name | Windows 10 name | What it is |
|---|---|---|---|
| 1 | `FLAME seq` | `FLAME` | the sequencer: its notes, CCs and clock, MIDI clock in, the host protocol (below). Up to v0.35b this was the only port, named `ORC FW seq`. |
| 2 | `FLAME DAW` | `MIDIIN2 (FLAME)` / `MIDIOUT2 (FLAME)` | **DAW mode** only: Mackie Control / HUI for a DAW (below). Nothing else uses it. |
| 3 | `FLAME FL STUDIO FIRE` (the port is named `FL STUDIO FIRE`, as on Akai's firmware; Linux puts the device name first) | `MIDIIN3 (FLAME)` / `MIDIOUT3 (FLAME)` | **Host mode** only (v0.49b): the Fire as a stock Akai Fire for software that drives one (below). Ignored while host mode is off. |

(The Windows names come from Windows itself, which names a device's extra ports this way. Newer Windows MIDI may show
the Linux names.)

**What needs what.** Everything in this guide works with just the Fire and whatever it plays, except two things that
only do something with the ORC, the owner's Raspberry Pi rig: its own use of **host mode** and the
host commands the Pi sends. Without the ORC they stay out of the way.

This guide is for **v0.52a** (2026-12-30: **for programs on a computer**: they can read and write whole patterns, and every host command also works on the third USB port; the Shortcuts list corrected). Before that **v0.51b** (2026-12-29: **SHIFT + a chord pad = its 7th** in CHORD mode, and clearing a chord slot is now SHIFT + hold). Before that **v0.51** (2026-12-23: **the mode buttons rearranged**, see "The mode buttons"; the launcher page is now **PERFORM mode**; **push SELECT there = keep the chain as a song**; **REC + PLAY = a one-bar count-in, STOP + PLAY = the same without recording**; **one colour list, and BROWSER > Paint colours everything**, see "Colours"; the Pi's DAW page is gone, host mode took its place). Before that **v0.50** (2026-12-23, by Sunghyun23, GitHub PR 8: **step and row timing**, **audition** and the **Note Map**, see "STEP editing quick reference"; gate, TIE and SLIDE moved to knob 4 on page 2, and a row's note / CC switch now needs SHIFT). Before that **v0.49c** (2026-12-14, GitHub issue 7: **STEP works in the song editor** again: it leaves the song editor for the steps, and STEP again opens the track faders; before, STEP did nothing there). Before that **v0.49b** (2026-12-12: **host mode** (was ORC mode) on a **third USB port** that speaks Akai's own protocol, the sequencer playing underneath; **PERFORM, NOTE and STEP reopen the view you left** (PERFORM now goes round FADERS -> UNIVERSAL -> the DAW page and is left with another mode button); in DAW mode **PERFORM flips** the fader / button views; NOTE mode's **SELECT = the melodic track** again, **ALT + SELECT = its channel**; CHORD's octave pads are cyan; the GRID < > lights no longer flicker when you hit DRUM pads, nor NOTE / DRUM while you scroll DAW faders). Before that **v0.49a** (2026-12-11, GitHub issue 6: a mute button or a lit step HELD 0.4 s or longer is a look, so letting it go no longer mutes the track or erases the step). Before that **v0.49** (2026-12-07: **REC records what you play**: a note sounds as long as you held it,
and with **BROWSER > Quantize off** (the first row) it also starts where you played it (drums too); see "Recording
what you play". UNIVERSAL (GitHub issue 5): **relative knobs**, **SELECT** and the **mute buttons** can be set up,
and a page change shows the page big) on **v0.48** (2026-12-03: CHORD = **4 one-row keyboards** again; **ALT + tap** a keyboard or a chord pad picks it and it **stays picked** after ALT is let go (pads dimmed): **SELECT = its channel**, **GRID = its octave**, **push SELECT = done**; CHORD's mute buttons do nothing; **SHIFT + DRUM = tap tempo** (DRUM again did nothing until v0.51); DRUM's ALT + tap a group works the same way (SELECT or knob 1 = its channel, knob 2 = pad 1's note, push SELECT = done); the launcher's chain reminder says PAT/SONG) on **v0.47** (2026-12-02: **hold STEP + SELECT**: turn = 4 tracks a click, push = jump T1 <-> M1; **STEP's knob banks = track bookmarks** (T1 / T5 / M1 / M5 to start); the STEP faders now flip when STEP is let go) on **v0.46** (2026-12-01: **8 songs** (the song editor's bottom pads 9-16); CHORD's mute buttons pick what SELECT / GRID change: 1 everything, 2 the chords, 3 keyboard 1, 4 keyboard 2; the two keyboards default to their own tracks (the chords, keyboard 1 and keyboard 2 = three places); the CHORD screen's channel no longer runs off the edge; the row buttons are called **mute buttons**, the Fire's own name) on **v0.45** (2026-12-01: **PATTERN/SONG = the launcher page + songs** (song mode back; tap tempo / info / mapping off it); **DRUM again / SHIFT + DRUM = tap tempo**; **8 drum groups** (GRID pages); **accent mode** = SHIFT + STEP; NOTE / CHORD: **SELECT = the channel**; CHORD: **2 two-row keyboards**; the triad row follows the scale) on **v0.44** (2026-12-01: **CHORD mode rebuilt**: a piano for the key (SHIFT = scales), octave and inversion pads, 8 slots, the triads; 4 scale keyboards on the right. The hold-NOTE key page and NOTE's layout choices are gone: NOTE = the bass layout from the key's root) on **v0.43** (2026-12-01: **4-note chords**: a melodic step, a recorded chord and a chord slot hold up to 4 notes; the step chord knob's sevenths keep their 5th) + MUTE mode's mute buttons without SHIFT (1 = clear, 2 = mute all, each again = back) and the playing pattern white; on **v0.42** (2026-12-01: **PATTERN/SONG = tap tempo** (its light = the beat), hold it on a pad / knob = what it sends + edit a knob's mapping, SHIFT + it = latched; **pad velocity** (BROWSER > Playing, or a knob); **song mode removed** (MUTE mode's chains instead)) on **v0.41** (2026-12-01: **MUTE mode redesigned**: tracks left with solo / hold / choke groups, a pattern launcher right with chains; undo / redo messages go by themselves) on **v0.40f** (2026-12-01: **hold a mute button + ALT = clear that track** in this pattern, ALT blinks while you hold it; see "Tracks") on **v0.40e** (2026-12-01: NOTE's pads start on the key's root in chromatic too, scale mode's default = rows an octave apart (Sequential), SHIFT + GRID = the root a semitone; "slot N cleared" goes by itself; 6.5 KB of flash freed for the next chord work, nothing else changes) on **v0.40d** (2026-11-30: the key page's layout = the Launchpad X's Note settings, chromatic / scale + an overlap each; a clearer MUTE screen) on **v0.40** (2026-11-30: new second views: **NOTE twice = CHORD mode**, **DRUM twice = MUTE mode**, **PERFORM twice = UNIVERSAL** (three times = the DAW page); **hold NOTE = the key and scale** (Launchpad X style), **SOLO** (SHIFT + a mute button), each step's own **velocity** (hold a step + SELECT); the MPC remote is gone, see "MUTE mode") on **v0.39g** (the FL Studio / FLAME start-up choice fixed) on **v0.39f** (2026-11-30: **FL Studio mode**, the Fire as FL Studio's own Fire, see below) on **v0.39s** (2026-11-30: about 14 KB of the Fire's RAM freed, nothing you play changes; the step memory grew from 20 to 24 KB) on **v0.39m** (2026-11-30: REC records notes from outside, see "MIDI" below) on **v0.39** (2026-11: **FLAME** with two USB ports (v0.36), **DAW mode** = Mackie Control / HUI on its
own port (v0.36), **PAINT mode** (v0.37), **BROWSER > About** with the version and the crash on record (v0.35), one
second view per mode button (v0.38: STEP x2 track levels, NOTE x2 UNIVERSAL, DRUM x2 the MPC remote, PERFORM x2 the
DAW page). **Removed in v0.36** to make room for DAW mode: the Pi VU bars and the ORC pads page; the light shows went
in v0.31r). Older history: **v0.29** (2026-10-24: **32 tracks** (T17-T24 added), **CC tracks**, **undo / redo**, the **roller / looper**; sections marked v0.29 below). **v0.21** (2026-10-14 night: ORC surface pads talk to the ORC by SysEx `0C`, no MIDI channel). **v0.20** (2026-10-14: knob banks on KNOB MODE, BROWSER menu pages Playing / Knobs / Display / Shortcuts / ORC surface, beat-mark settings). **v0.19**: ORC surface mode. **v0.18**: idle lights off by default. **v0.17** (2026-10-14: the 2026-10-13 review fixes wired in + host status 07). **v0.15** (2026-10-13; lights, menu, screens, PI VU and the heat looks were played and liked by the owner the same evening; the crash recorder came the same night). ("v0.16" is skipped: that name went to the parked HOST-mode firmware on branch `host-mode`.) v0.14 was (2026-10-07). Played and confirmed by the owner up to v0.11 ("This is awesome");
v0.12 is a round of fixes from a code review (see the end of this guide).

## The mode buttons (v0.51)

Every mode button has two views. Pressing it again flips to the other one, and coming back from another mode reopens
the one you left. A lit button = its first view, blinking = its second.

| Button | First view | Again | Also |
|---|---|---|---|
| **STEP** | the steps | track volume faders | hold + SELECT = jump through the tracks; SHIFT = accent; ALT = tap tempo |
| **NOTE** | the keyboard | CHORD | |
| **DRUM** | the drum groups | UNIVERSAL | **SHIFT + DRUM = tap tempo** |
| **PERFORM** (a tap) | PERFORM mode: mutes, solos and the pattern launcher | FADERS | **hold = FILL** |
| **PATTERN/SONG** | the song editor. **With a host connected** (such as the ORC; v0.51b): a tap = **host mode**, **held 0.4 s** = the song editor (held again = back) | **DAW mode** if a DAW has spoken on `FLAME DAW`, else back to where you were | in host / DAW mode: back to where you were. In PERFORM mode: hold + patterns = a chain. SHIFT = song mode on / off |

## Colours (v0.51)

There is **one list of 16 colours**, and everything picks from it: red, orange, amber, yellow, lime, green, mint, teal,
cyan, sky, blue, indigo, purple, magenta, pink, white. **All of it is done in one place: BROWSER > Paint.**

1. Press a mode button to say what you want to colour. The pads show that mode, but a tap colours instead of playing or editing (the sequencer plays on).
2. Hold SHIFT, tap a colour, let go.
3. Tap the thing. Tapping it again with the same colour puts its own design back.

| In Paint, press | A tap colours |
|---|---|
| **STEP** | the **track** on that row (everywhere, in every pattern) |
| **NOTE** | the **keyboard**: all roots, all the scale's other notes, or all the keys outside the scale |
| **NOTE** again | **CHORD**: the octave pads, the inversion pad, the piano, the slots, the major / minor / diminished chords, and on the right each keyboard's **track** |
| **DRUM** | that **drum group** (SELECT: groups 1-4 / 5-8) |
| **DRUM** again | that **UNIVERSAL pad** (SELECT = the page; empty pads have no colour; the same colour again = grey) |
| **PERFORM** | left half the **track**, right half the **pattern** |
| **PERFORM** again | that row's **fader** (the same colour again changes nothing) |
| **PATTERN/SONG** | back to free drawing, the page Paint opens on |

SELECT scrolls the tracks and faders. SHIFT + BROWSER leaves, back to the view you came from. Parts keep their
brightness: a dim key stays dim, a held one is bright. 

A track nobody coloured keeps its old one of 8 (repeating); three of those moved very slightly to be on the list, and every
8th track went from pale lavender to indigo. The knobs that used to turn colours are gone.

## The layout

- **32 tracks** (v0.29): 24 drum tracks T1-T24 and 8 melodic tracks M1-M8 (below). Scrolling down the
  list: T1-T16, T17-T24, then M1-M8. A drum track plays one note on one MIDI channel (or sends a CC: see
  CC tracks); the defaults are a GM drum kit on channel 10 (36 kick, 38 snare, 42 / 46 hats, 39 clap,
  37 rim, 41 / 45 / 48 toms, 49 crash, 51 ride, 56 cowbell, 54 tambourine, 70, 75, 63), and T17-T24 on
  notes 60, 61, 62, 64, 65, 66, 67, 68 on channel 10. The firmware never guesses what a note sounds
  like: that depends on where it's sent. Patterns saved by v0.28 or older load unchanged, with T17-T24 empty.
- **Up to 128 steps** per track, and **each track has its own length**, so tracks of different
  lengths drift against each other (polyrhythms).
- **32 patterns.** Each pattern keeps its own steps and track lengths, and has a colour. Track sounds
  (note, channel) and mutes are shared by all patterns, like a kit.
- The **pads show 4 tracks x 16 steps** at a time. Scroll through the tracks and page through the steps.

## CC tracks (v0.29)

Any drum track (T1-T24) can send a **CC instead of a note**: hold its mute button and **SHIFT**, then turn **knob 4** clockwise
(back = a note track again). The track display shows `CC` or `note`. On a CC track:

- **knob 2** (row held) picks the CC number (1-127), on the track's channel (knob 1);
- each lit step sends that CC once, with the value of the step's **knob 2 on page 2** (hold the step, KNOB MODE
  for page 2; no lock CC needed), or, if it has none, its level's velocity (soft 60, normal 100, accent 127);
- ratchets, gate, TIE / SLIDE and the track volume do nothing (a CC has no length); chance and conditions work;
- recorded DRUM-mode hits never go onto a CC track.

## STEP editing quick reference

These controls apply on the step grid. A row button is the MUTE button at the left of the row.
Hold the button through the first turn, then release it when you finish editing.

| Gesture | Result | Scope |
|---|---|---|
| Push SELECT | Toggle audition. The NOTE light brightens when enabled. | Off at power-up |
| Hold lit step + SELECT | Change velocity. Hold ALT for increments of 10. | Held steps |
| Hold lit step + knob 4 | Page 1 moves timing by 1/128 of a step. Hold the pad first, then SHIFT for increments of 8. | One offset per step, shared by all notes in a chord |
| Hold lit step + KNOB MODE, then knob 4 | Switch to page 2 for gate, TIE and SLIDE. | Held steps |
| Hold row + SELECT | Adjust the track volume, preserving step velocities. | All patterns, note tracks only |
| Hold row + knob 4 | Move the row earlier or later, keeping the gaps between hits. | Existing hits in the current pattern |
| Hold row + SHIFT + knob 4 | Turn left for notes, right for CC. Hold SHIFT before turning. | Drum track type across patterns |
| BROWSER > Note Map | Set Root Note, then select Map Chromatic or Map Major. | Drum track note assignments across patterns |

**Why did the row stop at +19?** The display shows how far you moved the row during
this hold. If one step starts at +45, moving by +19 puts it at +64. The entire row
stops there so the spacing stays intact. The edit includes all 128 positions, even
those past the current track length. Release the row and hold individual steps to
inspect their offsets. New hits start on the grid. There is no saved track offset.

**No sound after editing?** Check the track label. A CC track sends controller messages
and skips audition. Release the row, hold it again with SHIFT and turn knob 4 left to
restore notes. Check the channel with knob 1 and the pitch with knob 2. For a sound
module with consecutive pads starting at MIDI 36, set Root Note to 36 and choose
Map Chromatic. This overwrites note assignments across patterns. SHIFT + REC only
undoes pattern edits. It cannot restore a previous note map or track volume.

## Undo (v0.29)

**SHIFT + REC** puts a pattern's steps and track lengths back to how they were before its last edit, and says
`undo P3` on the screen for 2 seconds (v0.41). Press it again to **redo** (`redo P3`). One edit is:

- one step pad from press to release, including every knob turn while it was held;
- one SHIFT + pad (velocity) or ALT + pad (length) tap;
- one ALT + PATTERN copy (undo gives back the pattern it copied INTO);
- one track cleared with a mute button + ALT (v0.40f), or moved with a row button + knob 4;
- a whole **REC take**: from the first recorded hit until REC goes off or playing stops.

Holding a step just to look at it doesn't count as an edit. Undo covers only steps and lengths, not settings
(channels, notes, mutes, tempo, CC tracks). It holds one pattern of up to about 330 drum / 160 melodic steps;
a bigger one says `undo: too big`. It is lost at power-off.

## The roller / looper (v0.29)

Like the BeatStep Pro's: **hold KNOB MODE and the pads become the roller** (after a moment the pads change; a
quick tap of KNOB MODE still steps the knob bank). Hold a roller pad and the track(s) repeat; let go and they
carry on **exactly where they would have been**, because the sequencer's own count never stopped.

| Pads in each row | Do |
|---|---|
| Left 8 (amber, then cyan) | **all tracks** |
| Right 8 (that row's track colour) | **only the track on that row** |
| Left to right in each half | **1 bar, 1/2, 1/4, 1/8, 1/16** = loop that many steps (16 / 8 / 4 / 2 / 1) from the step about to play; then **1/32, 1/48, 1/64** = that step repeated 2 / 3 / 4 times per step (1/48 = sixteenth triplets) |

- Once a roller pad is down, KNOB MODE may be let go: the roll lasts while the pad is held.
- Several pads at once: a track's own pad beats the all-tracks ones; the newest pad wins. Sliding to another
  length keeps the loop's start.
- The playhead shows where a rolling track really is; the row's green side light = that track is rolling.
- It follows swing and an external clock (the same timing as normal playback). Recording while rolling records
  at the real position.

## Melodic tracks M1-M8 (v0.9)

Below T24 come **8 melodic tracks, M1-M8** (scroll down with SELECT; the track list says "mel").
On a melodic track **every step has its own note**; T1-T16 stay drum tracks (one note per track).

| Do | Gets |
|---|---|
| Tap an unlit pad (M track) | step on, with the track's current note (starts at C4) |
| Hold a lit step + knob 3 | that step's note (also becomes the track's current note) |
| Hold an M mute button + knob 1 | the track's MIDI channel (defaults M1 = 1 ... M8 = 8) |
| Hold an M mute button + knob 2 | the note new steps get |

**Audition (push SELECT on the step grid).** Press once to turn on MIDI previews and again
to turn them off. The NOTE light brightens when audition is on. It starts off at power-up.
Tap an empty step, turn knob 2 while holding a track button, or turn page 1 knob 3 while
holding a melodic step to hear the pitch on the track's MIDI channel.
Hold a lit step and turn SELECT to hear velocity changes (ALT for steps of 10), or
hold SHIFT and tap a lit step to hear its new velocity level. Previews use the same
track volume scaling as playback. For multiple held
steps you hear the last one selected. Each preview lasts up to 120 ms. This works stopped
or playing, including with external clock. Deleting a step and editing CC tracks stay silent.
A pitch already sounding from the sequencer on that channel is skipped.

**Gate (any track):** hold a lit step + **page 2, knob 4** = 25 / 50 / 75 / 95 % of the step (50 = default).
A long gate never cuts the next hit of the same note: the old note is ended first. On a swung step,
the gate and ratchets fit into the (shorter) time until the next step.

## Step settings: two knob pages (v0.11)

Hold a lit step and turn the knobs. **KNOB MODE** (the button left of the knobs) **pressed while you hold
the step** switches the page; its CHANNEL light = page 1, MIXER light = page 2. (With nothing held, KNOB MODE
switches the free-knob bank instead, see Knobs below.) Steps with any extra setting pulse gently.

| | Knob 1 | Knob 2 | Knob 3 | Knob 4 |
|---|---|---|---|---|
| **Page 1** | ratchet 1-4x | chance 100/75/50/25 % | note (melodic) | **timing** (early / late) |
| **Page 2** | **condition** | **lock value** | **chord** (melodic) | gate 25/50/75/95 %, then **TIE**, **SLIDE** |

- **Timing** moves the whole step, including chord notes, locks and ratchets. Hold a lit step and turn
  knob 4 on page 1 left to play earlier or right to play later. One unit is 1/128 of a step, about 1 ms
  at 120 BPM. The display shows the signed offset from the swung grid. Zero puts it on the grid.
  The range is -64 to +64 (half a step in either direction). For jumps of 8 units, hold the step
  first, then hold SHIFT while turning knob 4. Pressing SHIFT first cycles the step's accent.
  A loose recording beyond +64 can be turned back gradually.
  Hold several steps to shift each by the same amount. The display follows the last pad pressed.
  Early hits use the preceding step to predict the next beat. At transport start and while waiting
  for the first external clock measurement, early hits play on the grid.

- **Conditions** count the track's own loops since PLAY from the start: **A:B** plays on the A-th of
  every B loops (1:2, 2:2, 1:3 ... 4:4); **1st** / **not 1st**; **FILL** / **not FILL** (hold **PERFORM**
  = fill, its light shows it). They work together with chance. The count keeps going across pattern and
  song changes, so **1st** means the first loop after PLAY from the start, not after a pattern switch.
- **Parameter locks:** hold a track's mute button + **knob 3** to pick the CC it sends (none / 1-127).
  A step's lock value is sent on the track's channel just before its note. Steps without a value send
  nothing, so the last value stays. (Until the track has a CC, knob 2 does nothing and the screen says
  so.)
- **TIE** holds the note until the track's next note; if that note is the same, it carries on without a
  new strike. **SLIDE** also holds, but the next note starts before the old one ends (legato: mono synths
  glide). A hold ends at the latest one loop of the track later, and when the pattern changes.
- **Chords** (melodic steps): the step's note plus up to **three** more (v0.43; two before). Shapes: oct, 5th, maj,
  min, sus2, sus4, dim, aug, maj7, m7, 7, 5+oct; the sevenths are 4 notes since v0.43 (root, 3rd, 5th, 7th; before,
  the 5th was left out). In NOTE mode with REC on, notes played together land on one step as a chord (up to 4).
  A melodic step takes 11 bytes of step memory since v0.49 (8 since v0.43, 7 before), a drum step 5 (4 before), so a
  few fewer steps fit; your patterns from before load unchanged.
- **Recording what you play (v0.49).** Notes recorded with REC (NOTE and CHORD pads, and MIDI IN) are kept **as
  played**; steps you place by hand work as before, with gate, TIE and SLIDE.
  - **How long:** a melodic note sounds as long as you held it (to 1/128 of a step), written when you let go; a chord
    keeps its longest note. At most one loop of the track. A note still held at STOP ends there. While you hold a note
    longer than the loop, its step doesn't play over you. Gate, TIE and SLIDE don't apply to a recorded note; turning
    the gate knob on it makes it a hand-set step again (the gate from then on).
  - **Quantize** (BROWSER, the first row; one switch for everything, **on** out of the box): **on** = a recorded note or
    drum hit lands exactly on the nearest step, as before. **Off** = it goes on the step it came after and keeps how
    far after it you played (to 1/128 of a step), so it plays back where you played it. The switch decides how notes
    are written as you record them; what is already recorded plays as it was recorded either way.
  - A recorded note plays to its end like any other note, even if the track is muted or the pattern changes. A
    ratcheted or rolled step plays its gate, as before. Drum hits keep where they were played, not a length.

## Velocity and holding several steps (v0.40)

- **Hold a lit step and turn SELECT** = that step's own velocity, 1-127, one per click; **ALT + SELECT** = ten per
  click. A step that only had a level starts from it (soft 60, normal 100, accent 127). The screen's second line shows
  the track, step number, velocity and knob page (`T1 #5 v87 pg1`). Pad brightness and the size of the step on
  screen follow its velocity.
  SHIFT + SELECT is still the tempo.
- **SHIFT + a lit step** still cycles soft / normal / accent, and drops a SELECT velocity (the three levels are presets).
- **Hold several step pads** (any of the four rows) and every knob and SELECT edits **all of them at once, each by the
  same amount**: a hi-hat line keeps its shape as it gets louder (each step stops at 1 / 127 on its own); knob 3 moves
  every held melodic step's note together (drum steps ignore it). The screen says `3 sel` and the velocity range
  (`v60-110`). Up to 16 pads.
- **Letting go:** a held step that was edited stays; one pressed and let go untouched is a tap and turns off, as
  always, so pressing several lit steps together and letting go still clears them all.
- On a CC track the velocity is the value sent when the step has no lock value.
- DRUM mode's **16 levels** pads record their exact velocity (before v0.40: rounded to soft / normal / accent).
- Every step saved before v0.40 plays exactly as it did. A step now takes 4 bytes (drum) / 7 (melodic; 8 since v0.43)
  instead of 3 / 6, so the step memory holds fewer steps (see "Room for steps" under Saving). A pattern saved by v0.40
  also loads in an older firmware (without its velocities).

## Controls

### Steps

| Do | Gets |
|---|---|
| Tap an unlit pad | step on (lights at once) |
| Tap a lit pad | step off (on release). Held 0.4 s or longer it stays (v0.49a: hold it just to look at its ratchet / chance / note) |
| SHIFT + lit pad | velocity: accent (127) -> soft (60) -> normal (100) |
| Hold lit pad(s) + SELECT | their velocity 1-127 (ALT: x10), see "Velocity and holding several steps" |
| ALT + pad | that track's length = up to that step (1-128) |
| Hold a lit pad + knob 1 | ratchet: 1x, 2x, 3x or 4x hits within the step |
| Hold a lit pad + knob 2 | chance: 25 / 50 / 75 / 100 % (clockwise = more likely) |

Steps past a track's end stay dark. Steps with any setting beyond plain on (ratchet, chance, gate,
condition, lock, chord, tie / slide, length) gently pulse. A held step stays tied to that step: if the view,
page or pattern moves while you hold it, the hold is dropped (let go and press again).

### Moving around

| Do | Gets |
|---|---|
| GRID left / right | step page: 1-16, 17-32 ... 113-128 |
| SELECT turn | scroll tracks one row (clockwise = down the list) |
| **Hold STEP** + SELECT turn (v0.47) | scroll tracks **4 at a time**, one page a click |
| **Hold STEP** + push SELECT (v0.47) | **jump** between the first drum track (T1) and the first melodic track (M1), back and forth |
| SHIFT + PATTERN up / down | scroll tracks four rows |

### Patterns

| Do | Gets |
|---|---|
| PATTERN up / down (quick press) | next / previous pattern (1-32). While playing, the switch waits for the end of the 16-step bar (the arrow blinks until then). |
| **Hold** PATTERN up or down | the **pattern picker**: the top two rows are patterns 1-16 and 17-32. Tap one to switch to it (queued to the bar while playing). Bright = current, blinking = queued, **grey = empty**. |
| ALT + PATTERN up / down | copy the current pattern into the next / previous one and go there |

### PATTERN/SONG: songs (v0.51; the launcher moved to PERFORM)

| Do | Gets |
|---|---|
| PATTERN/SONG (with a host connected: **hold** it 0.4 s) | the **song editor** (its yellow light is on). In PERFORM mode it acts when let go, because held it makes a chain |
| PATTERN/SONG again | **host mode** (a host is connected) / **DAW mode** if a DAW is (see "The mode buttons"), else **back to the view you came from**; **STEP** = the steps |
| **Hold PATTERN/SONG + tap patterns** (in PERFORM mode) | a **chain** of up to 16; letting go then stays in PERFORM mode |
| **Push SELECT** (in PERFORM mode, with a chain) | **keep the chain as a song**: the current song if it is empty, else the nearest empty one; never over a song. Each pattern gets its length in bars. The screen says e.g. `chain>song 3` (`songs full` when all 8 are taken). The chain plays on |
| SHIFT + PATTERN/SONG | **song mode** on / off (green light = on). Turned on while playing, the song joins at the next bar. A launcher tap turns it off |
| In the editor: top row | select a slot (white). A dim pad marks where the next slot can go |
| In the editor: rows 2 and 3 | the selected slot's pattern: 1-16, 17-32 (coloured; empty patterns grey) |
| In the editor: bottom row, pads 1-8 | the selected slot's number of bars |
| In the editor: bottom row, pads 9-16 (v0.46) | **songs 1-8**: tap one to edit it and to play it in song mode (the current one white, songs with slots cyan, empty ones dim). Playing, a new song starts from its first slot at the next bar. Your song from before is song 1 |
| In the editor: SHIFT + slot | clear that slot (later slots move up) |
| PATTERN up / down (song mode) | jump to the next / previous slot at the end of the bar |

There are **8 songs** (v0.46), each up to **16 slots**; each slot plays one pattern for 1-8 bars (16 steps each), then the next slot, looping at
the end; it ends at the first empty slot. PLAY after STOP starts the song from slot 1. The screen's top line shows e.g.
**S2/4 P3 1/2**: slot 2 of 4, pattern 3, bar 1 of 2. (Song mode was out in v0.42-v0.44; a song saved before plays again.)

### Playing

| Do | Gets |
|---|---|
| PLAY | start / stop (resumes where it stopped) |
| **Hold REC + PLAY** (stopped) | a one-bar count-in, then record from step 1 (v0.51) |
| **Hold STOP + PLAY** | the same count-in, then just play (REC off) (v0.51) |
| STOP | stop and rewind |
| SHIFT + SELECT turn | tempo +-1 BPM (add ALT: +-10), 40-300 |
| Knob 1 | swing 50-75 % (delays every second 16th) |
| SHIFT + PLAY | MIDI clock out on / off |
| **SHIFT + DRUM** (v0.45; since v0.48 the only DRUM tap) or **ALT + STEP** (v0.24), tapped | **Tap tempo.** Tap the beat: the 2nd tap sets the tempo (the big number pops up) and every further tap refines it, averaged over the last 8 taps so a sloppy tap barely moves it. A pause of over 2 s starts a new count (the first tap of a count changes nothing); a sudden big change of speed (or a missed or very late tap) restarts the count instead of averaging two tempos, and the OLD tempo stays until a 3rd tap confirms the new one (so one sloppy tap never flashes a wrong tempo); two taps under 150 ms apart count as one. Does nothing while an external clock drives the tempo. A plain STEP is unchanged. |

### Tracks

| Do | Gets |
|---|---|
| Tap a mute button | mute / unmute that track (red side LED = muted). Several rows can be pressed together: each one mutes (2026-10-19; before, only the last one pressed did). Held 0.4 s or longer it does not mute (v0.49a: hold it just to look at the track's channel / note) |
| Hold a mute button + **ALT** (v0.40f) | **clear that track** in this pattern: every step goes (its length, channel and note stay). ALT blinks while a mute button is held to show it does something; letting the row go afterwards does not mute. Only in STEP mode with the steps showing. One undo (SHIFT + REC) brings them back. Other patterns are untouched |
| SHIFT + tap a mute button (v0.40) | **solo** that track: only soloed tracks play. More SHIFT + taps add / remove tracks; when none is left soloed, your mutes are exactly as they were (solo never changes them and is never saved). On the launcher page, SHIFT + a soloed track ends the whole solo |
| Hold a mute button + turn **SELECT** | On the step grid, adjust the track volume (0–127) across all patterns, like the STEP faders. This scales playback velocity without rewriting individual steps. Does not affect CC tracks. |
| Hold a mute button + turn **knob 4** | On the step grid, move all hits on that track in the current pattern, including other pages and steps beyond its current length. One click is 1/128 of a step. Turn left for earlier, right for later. The display shows the total change (sh) since you pressed the row button. When a step reaches the timing limit the whole row stops together. Release the row button before using knob 4 for note/CC selection again. SHIFT + REC undoes one gesture if the pattern fits the undo buffer. |
| Hold a mute button + knob 1 | that track's MIDI channel (1-16, default 10) |
| Hold a mute button + knob 2 | that track's note (shown as a note name and number, e.g. C2 (36); 60 = C4); on a CC track its CC number |
| Hold a mute button + **SHIFT** + turn **knob 4** | On the step grid, turn left for notes or right for CC (drum tracks only). Hold SHIFT before the first turn. Release the row button to finish. |

### The free knobs: 4 banks (v0.20)

When nothing is held, the four knobs do what the current **bank** says. **KNOB MODE** (nothing held), tapped,
steps banks 1 -> 2 -> 3 -> 4 -> 1 when it is let go (v0.29: held, it is the roller); the four little lights next to it (CHANNEL, MIXER, USER 1, USER 2) show which.
(While you **hold a step**, KNOB MODE still flips that step's knob page, and the lights show the page.)

**In STEP mode each bank is also a place in the track list** (v0.47, a tester's idea): switching banks jumps the
step rows to that bank's tracks, so each bank = its own tracks + its own knobs. Out of the box **bank 1 (CHANNEL) =
T1-T4, bank 2 (MIXER) = T5-T8, bank 3 (USER 1) = M1-M4, bank 4 (USER 2) = M5-M8**. Scroll (SELECT, SHIFT + PATTERN,
hold STEP + SELECT) while a bank is on and that bank remembers the new place (saved with the settings). E.g. drums on
bank 1, bass and stabs on bank 3, pads and FX on bank 4.

| Bank | Out of the box |
|---|---|
| 1 | knob 1 = **swing**, knobs 2-4 = relative CC **17 / 18 / 19** on channel 1 (exactly the old knobs) |
| 2 | CC 20 / 21 / 22 / 23 on channel 1 |
| 3 | CC 24 - 27 |
| 4 | CC 28 - 31 |

Set any knob up in **BROWSER > Knobs**: it sends **swing**, **tempo**, or **CC 1-127**, on any **channel**, as
**relative** (65 = one step clockwise, 63 = one step back) or **absolute** (the knob moves a value 0-127 and sends
it; it starts at 64 after power-up). Saved. Works with any gear; on the ORC, a knob's CC can be mapped to a named
module's parameter on `/pads` like a pad.

**Each section has its own banks (v0.29):** STEP, NOTE (CHORD mode uses NOTE's) and DRUM (the launcher page uses DRUM's) each keep their own 4 banks and
their own current bank, so the knobs can do something different in each. KNOB MODE steps the bank of the section
you are in, and the lights show it. BROWSER > Knobs opens on the section you were in (its **Section** line picks
another). After the update all three start as copies of the banks you had, so nothing changes until you edit one.
(The MPC remote had a fourth set until v0.40; it is no longer offered.)

## Live play: STEP / NOTE / DRUM (v0.8)

The three mode buttons choose what the pads do (the lit one is active). The sequencer keeps playing
in every mode. Live pads play at the **pad velocity**, 100 unless you change it (v0.42: BROWSER > Playing > Pad velocity,
or a knob set to "pad velocity" in BROWSER > Knobs). **SHIFT + STEP** (the printed ACCENT, v0.45) turns **accent mode** on / off: while it
is on (the STEP light blinks fast) every live pad plays at accent (**127**) and every step you tap in goes in as an accent.
(Before v0.45, holding SHIFT on a pad was the accent; it no longer is.) The pads themselves are
on / off contacts: how hard you hit them does not change the velocity.
Letting go of a pad always ends the exact note it started, even after a mode or octave change.

| Mode | Pads |
|---|---|
| **STEP** | edit steps (everything above) |
| **NOTE** | a keyboard: each row a fourth (5 semitones) above the one below, 31 notes. lit in the **key** (set on CHORD mode's piano, v0.44): the root light blue and the scale's other notes dim white, the rest dark; held = green. The bottom-left pad is the root |
| **DRUM** | four 4x4 groups of pads side by side, one colour each. Pad 1 bottom-left, pad 16 top-right (MPC numbering) |

### NOTE mode

| Do | Gets |
|---|---|
| GRID left / right | octave down / up |
| SELECT turn | which melodic track it plays (M1-M8) (v0.49b: back as before v0.45) |
| ALT + SELECT turn | the **MIDI channel** its track goes out on (v0.49b, as in DRUM and CHORD) |
| REC (while playing) | record what you play into that track at the nearest step, notes included |
| Two pads on the same note | the note keeps sounding until the last of them is let go |
| NOTE again (v0.40) | **CHORD mode** (below), and back (NOTE's light blinks while it is up) |

A note played here also becomes that track's current note, so steps tapped in afterwards get it.

**The layout (v0.44: one, fixed)**: every semitone, rows a fourth apart like bass strings, the bottom-left pad = the
key's **root**; the key's notes are lit. The key (root + scale) is set in CHORD mode, on its piano (below). GRID moves
the pads by an octave. (v0.40-v0.43 had a key page on a held NOTE and a choice of layouts; the owner's call 2026-12-01:
two set layouts, this one and CHORD mode.)

### CHORD mode (v0.44)

**Tap NOTE twice** for CHORD mode; NOTE again goes back. The pads are two halves of 4 x 8 (the owner's design).

**Left half, top to bottom:**

| Pads | Gets |
|---|---|
| Rows 1-2: a **piano** (black keys over white ones, one octave plus the high C) | tap a key = the key's **root**, at once (the root bright white, the key's notes dim). The **high C** = root C with the chord pads an octave up (a move up resolves upward) |
| SHIFT + those 16 pads | the **16 scales** (bottom row 1-8, top row 9-16: Minor, Major, Dorian, Phrygian, Mixolydian, Melodic Minor, Harmonic Minor, Bebop Dorian, Blues, Minor Pentatonic, Hungarian Minor, Ukrainian Dorian, Marva, Todi, Whole Tone, Hirajoshi); the current one white |
| Top row, the gap pad on the left / right | the chord pads an **octave down / up** (cyan since v0.49b, brighter the further you went; -3 to +3) |
| Top row, the middle gap pad | the next **inversion** (root, 1st, 2nd, 3rd, then back; light green getting darker): the lowest note goes up an octave each step |
| Row 3: **8 chord slots** | tap = play it. **Hold one and play up to 4 keys** on the keyboards: let go = saved (the lowest note is its root). **SHIFT + hold** (0.4 s) = cleared; a SHIFT + tap does nothing (v0.51b). Dark purple = empty, teal = saved |
| Row 4: **the key's triads** | one pad per scale degree (the scale's notes 1-3-5 from it), then chord I an octave up; a scale of fewer than 7 notes leaves the last pads dark (v0.45: a 5-note scale's pad 6 played the same chord as pad 8). Amber = major, blue = minor, dusty rose = diminished / other (in every inversion since v0.51b). **SHIFT + a pad = the chord with its 7th** (v0.51b), the scale's own: C major gives Cmaj7 Dm7 Em7 Fmaj7 G7 Am7 Bm7b5. SHIFT counts when you tap, so it can be let go while the chord sounds. In the 6-note scales (Blues, Whole Tone) the added note is the root an octave up; the 5-note scales' is not a usual 7th |

The triads and slots play on **NOTE's track** (NOTE mode's SELECT picks which one) and follow the octave and
inversion pads.

**Right half: 4 keyboards** (v0.48, as in v0.44; v0.45-v0.47 had 2 of two rows), one per row, each the first 8
**scale's notes** from the key's root (a scale of fewer notes carries on into the next octave). Each has its **own
melodic track and octave** (defaults: keyboard 1 (top) on the melodic track after NOTE's, keyboard 2 on the one after
that, and so on, so the chords and the 4 keyboards go to five places, each on its own channel; from C5 on top down to
C2). Each track has its own channel, so changing a keyboard's channel changes only that keyboard (unless two share a
track). Each is in its track's colour, the root pads brighter.

**Changing a channel or an octave (v0.48, like DRUM mode):** hold **ALT** and **tap a key** of a keyboard (that
keyboard) or **any left-half pad** (the chord pads); nothing plays. It **stays picked when you let go of ALT** (the
other keyboards' root pads go dim, the screen says "SEL/GRID, push=ok"): **SELECT = its MIDI channel**, **GRID = its
octave** (for the chord pads, the same as the cyan octave pads). **Push SELECT** when done ("done"): back to normal
play, where SELECT and GRID do nothing in CHORD. Changing mode ends a pick too. The pads still play while a pick is
open. The screen always shows the last pick: its track, channel and octave.

- **REC** records a chord pad as **one step** with up to 4 notes (its note + 3 more), onto NOTE's track; keys record like
  NOTE mode.
- Accent mode (SHIFT + STEP) plays keys, triads and slots at accent. A chord's notes end when you let go, unless another held pad still holds one.
- The mute buttons do nothing here (v0.48; v0.46-v0.47 they picked what SELECT / GRID changed).
- The key, the scale, the chord pads' octave and inversion, the slots and each keyboard's track and octave are saved. An
  older save starts at C major (or the key it had), octave 0, root position.
- The scales' notes are Ableton's for the same names (Novation says the Launchpad's list matches its Components editor).

### DRUM mode

**8 groups** (v0.45; 4 before), four on the pads at a time: **GRID right = groups 5-8, GRID left = groups 1-4** (the
GRID light toward the other page is lit). Each group has its own **MIDI channel** (defaults 10, 1, 2, 3, 4, 5, 6, 7)
and plays **16 notes** up from pad 1's note (default 36). So each group can drive a different box (ORC drums, MPC, SP-404 ...). (In the code a group is still called a
grid.) The groups' old "MPC pads" map was dropped in v0.29b (a group saved on it plays notes again); the MPC remote that
replaced it is gone too since v0.40 (make it a UNIVERSAL page instead).

**16 LEVELS** (v0.29b, like the MPC's): tap the **top mute button** (the mute button beside the top pad row; lit while
on). It takes the **last pad you hit**: all 16 pads of that pad's group play that pad's note, pad 1 softest (velocity 8)
up to pad 16 = 127 in even steps (SHIFT does nothing; the pads light dim to bright). Nothing hit yet: group 1's pad 1.
Tap it again for the normal pads. A recorded hit keeps its exact velocity (v0.40; before, it was rounded to soft /
normal / accent). Not saved:
it is off after power-up.

| Do | Gets |
|---|---|
| ALT + tap a group | choose the group to edit (the others dim). v0.48: it **stays chosen when you let go of ALT**, until you **push SELECT** (or change mode) |
| then knob 1 or SELECT (v0.48) | its channel |
| then knob 2 | pad 1's note |
| Top mute button | **16 levels** on / off (above) |
| REC | record on / off (yellow LED) |
| **Hold REC + PLAY** (stopped, v0.51) | **count in, then record**: one bar of 4 beats, a big white 4 x 4 square per beat from left to right, then the pattern plays from step 1 with REC on. PLAY or STOP during the count ends it. No count-in while an external clock runs the tempo; nothing sounds during it |
| SHIFT + DRUM (v0.48) | a **tap-tempo** tap (the printed TAP), from any mode. DRUM again opens UNIVERSAL (v0.51; see "UNIVERSAL mode" below) |

**Recording:** with REC on and the sequencer playing, each hit is written at the step it's nearest to
**by when that step sounds** (with swing, odd steps sound later, and a hit just behind one belongs to
it). If that step hasn't played yet, it doesn't play its note a second time. A hit just before a bar
where the pattern (or song slot) changes goes into the pattern that's about to play. It goes to the track that already plays that note on that channel. If none
does, the first track with no steps in any pattern takes over that note and channel (screen:
`rec>T7`). If every track has steps, the hit plays but isn't recorded (`no track`). Recording never
turns an accent back into a normal step.

A pad lights white while held and flashes when the sequencer plays its note. The screen lists the
four groups (e.g. `G2 ch1 C2-D#3`; a 16-levels group: `G1 ch10 C2 16 lv`).

In NOTE and DRUM modes the mute buttons do nothing (v0.40; before, they muted the 4 tracks STEP mode last showed, with
their lights off), except DRUM's top one (16 levels). REC records in NOTE, CHORD and DRUM modes; in STEP mode it only lights.

### PERFORM mode (v0.51; "the launcher page" v0.45-v0.50, "MUTE mode" v0.41-v0.44)

**Tap PERFORM** to open this page (v0.51; PATTERN/SONG in v0.45-v0.50): the tracks on the left, the patterns on the right,
for playing your patterns back in any order, live, while muting and soloing. Any mode button leaves it. (v0.41 redesign; v0.40's
group pads and its CLEAR / UNSOLO mute buttons are gone.)

**The left half: the 32 tracks**, one row of 8 each, from the bottom: T1-T8, T9-T16, T17-T24, M1-M8. Each in its track
colour: bright = playing, dim = muted, white flash = it just played, dark = no steps anywhere.

| Do | Gets |
|---|---|
| Tap a track | **mute / unmute** it |
| SHIFT + tap a track | **solo** it. While a solo is on, SHIFT + another track **adds** it to the solo |
| Tap a soloed track | it **leaves** the solo (the last one out = no solo) |
| Hold a track that isn't soloed, while a solo is on | it plays **while you hold it**, back out when you let go (at once, whatever the timing) |
| SHIFT + tap a soloed track | **the solo ends**: your mutes exactly as they were |
| ALT + tap tracks | put them in / take them out of the current **choke group** (below) |
| ALT + SELECT | which choke group ALT + taps edit (1-8, each its own colour) |

**Choke groups** (like open and closed hi-hats): when a track in a group plays a new note, the other tracks in that
group stop sounding: their notes still held (the gate, a long gate, TIE / SLIDE, ratchet hits still to come) end at
once. A track is in one group at most. Hold ALT to see them: every grouped track in its group's colour, the current
group blinking. Saved. The Fire can only end notes: a sound your drum machine plays as a one-shot (ignoring note-off)
keeps ringing; set the choke in the drum machine for those.

**The right half: the 32 patterns**, one row of 8 each, from the bottom: 1-8, 9-16, 17-24, 25-32. **White = playing**
(v0.43; before, its own colour at full, too close to the rest), blinking white = next, middle = in the chain, dim = the
rest, grey = empty.

| Do | Gets |
|---|---|
| Tap a pattern | it plays **from the next bar** (stopped: at once). Tap the playing one = nothing queued |
| ALT + tap a pattern | it plays **at once**, carrying on from the same step (the beat doesn't trip) |
| Hold PATTERN/SONG + tap patterns (v0.45; SHIFT + tap in v0.41-v0.44) | a **chain**: they play in the order you tapped, each for its length (its longest track, in bars), then back to the first. Started while playing, it begins at the next bar. Up to 16. A plain tap, ALT + tap, PATTERN up / down or the picker ends it. **Push SELECT = keep it as a song** (v0.51); otherwise it is not saved |

Your mutes and solos stay as they are through every pattern change.

| Mute button | Does |
|---|---|
| 1 | **clear** (v0.43): every mute off and any solo ended; again = the mutes and the solo you had, if nothing changed in between (otherwise it clears again) |
| 2 | **mute all** (v0.43; it ends a solo too, which would still play over it); again = the mutes and the solo back, the same way |
| 3 | nothing |
| 4 | **timing**: at once (off), the next beat (green), the next bar (red). While playing, a mute or solo then waits for that beat / bar (its pad blinks until it lands), like the MPC5000 / MPC X mute quantise. Stopped, it lands at once. Saved. It applies to the mute buttons' mutes in STEP mode too |

**The screen:** "1 clear (+ back)", "2 mute all (+ back)", the chain (e.g. "chain 3>5>1", or the reminder
"PAT/SONG+pat: chain"; up to v0.47 it said "SH+pattern: chain", left over from v0.41-v0.44), "4 timing: next bar" (or at once / next beat). While PATTERN/SONG is held with a chain, the last line says "push SELECT = song". The header says PERFORM, or PERF solo while a solo is on. With ALT
held: the current choke group and how to edit it.

Mutes are the same ones STEP mode's mute buttons set (shared by all patterns, saved). Solo is never saved.

**The MPC remote (v0.28-v0.39) is gone.** Its map was the owner's own; it lives on as a UNIVERSAL page file in the ORC
repo (`orc/fire/mpc1000_universal_page.json`, 55 pads on channel 14), to load from the ORC's /control page.

## Faders (v0.13)

**Tap PERFORM twice** to open the faders (its yellow light blinks; v0.51); PERFORM again = PERFORM mode, STEP / NOTE / DRUM
leave. (**Holding** PERFORM is still FILL; its red light shows that.)

Up to **32 faders**, 4 rows at a time. Each row is one fader in its own colour, lit up to its level (the pads are bright up to the level and the pad AT the level is dim; everything above it is dark; at level 0 the first pad is the dim one; changed 2026-10-19).
Each fader sends one CC on one channel.

| Do | Gets |
|---|---|
| Tap a column | jump to that level (left = 0, right = 127) |
| Knobs 1-4 | fine-tune the 4 visible faders (knob 1 = top row) |
| SELECT turn / SHIFT + PATTERN | scroll faders one / four at a time |
| Tap the mute button of the empty row (dim mark, "+ mute button: add") | add a fader: next channel, CC 7, next colour |
| SHIFT + a fader's mute button | remove it (the ones below move up) |
| Hold a fader's mute button + knob 1 / 2 | its CC / channel |
| Tap a fader's mute button | send its level again |

The first time, there are 16 faders: CC 7 (volume) on channels 1-16. Fader levels are kept with the
next save (moving a fader doesn't start one by itself); adding, removing and setting up faders save.

**Faders follow the host (v0.31c):** a Control Change sent TO the Fire over USB (from the Pi, e.g. REAPER's faders through a
bridge) on channel C, CC N sets every fader set up as channel C / CC N to that value, in any mode (the pads show it when
FADERS is on screen). Nothing is sent back and it starts no save (the level rides along with the next one, like a fader you move).

## FL Studio mode (v0.39f): the Fire as FL Studio knows it

For people who like the Fire with FL Studio: the Fire can start up as **a stock Akai Fire**, so FL Studio's own Fire
script runs it exactly as before, without flashing the original firmware back.

| Do | Gets |
|---|---|
| **BROWSER > Start as > FL Studio**, then SELECT (or BROWSER) to finish the edit | the setting is saved and the Fire restarts as FL Studio's Fire (a second or two) |
| **Hold BROWSER while you plug the Fire in** | the OTHER one, this time only: FLAME when it is set to FL Studio, FL Studio when it is set to FLAME. This is the way back: in FL Studio mode every button belongs to FL. |

What a computer sees in FL Studio mode: Akai's own USB device (09e8:0043) named **FL STUDIO FIRE**, with ONE port
(Linux: `FL STUDIO FIRE Jack 1`), like Akai's firmware. FL Studio finds it by that name. The pads, buttons, knobs,
SELECT, screen, pad colours and button lights all speak Akai's protocol. FLAME's own sequencer stays stopped and
deaf for that whole power-up (it ignores clock, transport and notes), so FL never gets a note it did not ask for.

**Not like the original firmware (yet):**
- **No pad velocity:** every pad hits at velocity 100 (FLAME has not reproduced how Akai's firmware measures how hard a
  pad is hit; `fw/VELOCITY_NOTES.md`).
- **No knob touch:** Akai's knobs also sense a finger; FLAME does not.
- **Button colours:** which of a two-colour button's colours is which was set from FL's script. In FL Studio they
  looked right to the owner, but they were never compared side by side with a stock Fire. A wrong colour is a one-line
  change (`hostm.c`, `FL_LED`).
- Tested on the author's Fire from a Raspberry Pi (2026-11-30): the USB name and ID, every kind of press, the button
  lights, pad colours, the sequencer staying silent. **Tried in FL Studio 20 on Windows** (its built-in Fire support,
  the same day): FL found the Fire and it worked. Newer FL Studio versions (the Python Fire script) are not tried yet.

## DAW mode (v0.36): the Fire as a Mackie Control / HUI surface

Plug the Fire into a computer and it can drive a DAW the way a Mackie Control (MCU) or HUI controller does: faders,
mute / solo / record-arm / select, the transport, banking, the knobs as V-pots. No Pi, no driver. It talks on the
Fire's **second USB port** (`FLAME DAW`; on Windows 10 `MIDIIN2 (FLAME)` / `MIDIOUT2 (FLAME)`), so the sequencer on the
first port is not touched and keeps playing underneath.

**In the DAW:** add a Mackie Control (or HUI) control surface and give it the FLAME DAW port as both its input and its
output. Most DAWs open their MIDI ports only when they start, so plug the Fire in first.

**On the Fire:**
- **BROWSER > DAW protocol**: **auto** (the default: it waits and follows whichever protocol the DAW speaks first),
  **MCU** or **HUI**. Saved.
- **BROWSER > MCU/HUI/DAW** starts DAW mode (it says `no computer` when the Fire is not plugged into one). **SHIFT +
  BROWSER** leaves, as in host mode; the screen says `DAW off`.
- The screen's top line says `DAW auto` / `DAW MCU` / `DAW HUI`, with `waiting` until the DAW has said anything. Below:
  the 8 track names (the DAW's, else 1-8), the DAW's time display, and which knobs are which.
- What the DAW has sent is kept while you are out of DAW mode (the port is listened to from power-on), so going back
  in shows the DAW's current names and levels.

Two views; it opens on the fader view. **PERFORM flips between them** (v0.49b), **STEP** = straight to the button view (the lit button shows which):

| Fader view (PERFORM) | Does |
|---|---|
| Pads | 4 rows = 4 of the DAW's tracks (8 + Master with MCU, 8 with HUI); tap a column to set that track's fader (left = bottom). Plays exactly like FADERS. |
| Knobs 1-4 | fine-move the 4 visible faders |
| SELECT turn | scroll the rows; past the first / last one the DAW moves one track |
| Mute buttons | that track's MUTE |

| Button view (STEP) | Does |
|---|---|
| Pads, top row to bottom | **REC** (red), **SOLO** (yellow), **MUTE** (orange), **SELECT** (white) for 8 tracks, 2 pads per track. Lit = on in the DAW, dim = off. |
| Knobs 1-4 | the V-pots of tracks 1-4; **push SELECT** for tracks 5-8 (the screen says which) |
| SELECT turn | the jog wheel |

| Either view | Does |
|---|---|
| PLAY / STOP / REC | the DAW's transport; their lights show the DAW's |
| PATTERN up / down | bank: the previous / next 8 tracks |
| GRID left / right | move one track left / right |

A fader you move is "touched" while you move it and let go half a second after you stop, so the DAW's automation
behaves.

**Tested:** MCU with REAPER on a Windows PC (the owner, on v0.36). **Not tested yet:** HUI with Pro Tools (or any HUI
host), Logic, Ableton, Cubase, Bitwig, FL Studio. The protocol bytes come from public documentation and other people's
work, not from a real HUI host: if your DAW does something odd, please report it (see the README). Meters are not shown.

## Host mode (v0.49b; "ORC mode" v0.33-v0.49a): software drives the whole Fire, the sequencer keeps playing

**BROWSER > Host mode** hands the Fire to software on the computer, through the Fire's **third port** (`FL STUDIO
FIRE`, see the ports table), which speaks **exactly Akai's own protocol**: the pads and buttons go out as Akai's
notes, the knobs as its CCs 16-19, SELECT as CC 118; the pad colours, the screen and the button lights come in as
Akai's firmware takes them. So software written for a stock Fire can drive it. **The Fire's own sequencer keeps
playing underneath** on port 1, on its own clock or the external one; you just cannot see or edit it until you
come back.

- **Getting there:** BROWSER > Host mode, or, when a host is connected (one that sent `0E 01`, such as the ORC), a **tap on PATTERN/SONG** (v0.51b;
  twice in v0.51). The sequencer's lights and screen stay until the host's first message, or 100 ms, so nothing flashes in between.
- **Back to the sequencer: PATTERN/SONG** (v0.51) or **SHIFT + BROWSER**, to the view you came from. The host never sees
  those two; SHIFT or ALT + PATTERN/SONG still go to it.
- **The ORC** (the owner's Raspberry Pi rig) uses it for its Fire surface: it can also turn host mode on (`21 01`) and
  keeps it alive; if it then goes quiet for 5 seconds (unplugged, restarting) the Fire comes back by itself and the
  status line says `host gone`.
- Software that only speaks Akai's protocol (entered from the menu) is never timed out: PATTERN/SONG or SHIFT + BROWSER is the way back.
- **FL Studio:** its built-in Fire support finds a Fire by name. On Linux / macOS the third port carries that name; on
  Windows 10 every extra port is named after the device (`MIDIIN3 (FLAME)`), so FL may need "Akai FL Studio Fire" picked
  by hand for that port (not tried yet). **FL Studio mode** (below) still makes the whole Fire a stock one.
- Entering lets go of anything held (live notes, a roll, latched UNIVERSAL pads), so nothing hangs.
- Nothing is saved or changed by host mode; it is off at power-on.
- v0.33-v0.49a ("ORC mode") sent the presses as SysEx `22` / `23` on port 1 instead; the ORC needs hello version 10 now.
- The older, smaller **ORC pads** page (only the pads went to the ORC's `/pads` layout) was removed in v0.36.

### Brightness: 22 steps instead of 8 (v0.33)
Every light used to have 8 brightness steps; the ORC's colours looked washed out on them. Now there are 22.
The sequencer's own lights use the same 8 as before (each is exactly the same brightness: step k of 7 = fine
level 3 x k of 21), and host mode's colours use all 22 through a curve (`24`, below; 2.0 at power-on) so dim
colours stay dim and distinct. How it is done: a light is switched on in k of every 21 chain refreshes, spread
evenly, instead of k of 7. **The chain interrupt's timing and its button scan are unchanged** (still one pass
every 500 us): the 2026-10-13 attempt at finer brightness changed both and broke SHIFT + pad; this does not
touch them. The slowest blink, on the very dimmest step only, is 95 times a second.

**Finer still since v0.34:** while host mode is on, the LED interrupt also runs a second, short slot whose steps are a
tenth the size of the normal ones, so host mode's colours get about 200 brightness steps instead of 22. The sequencer's own lights are unchanged.

## PAINT mode (v0.37): paint the pads

A very simple paint box, for kids and for art. **BROWSER > Paint** to start (no computer needed); **SHIFT + BROWSER**
goes back to the sequencer, which keeps playing underneath the whole time.

- **Tap a pad** to paint it the picked colour. Tap it again (same colour) to wipe it back to black.
- **Hold SHIFT** and the pads show the palette (see "Colours"). The picked one blinks. Tap a block to pick it, let go of
  SHIFT and paint.
- **The four mute buttons are four saved paintings.** Tap one to load it; **hold one for a second** to save the
  canvas into it. A saved slot's button is lit green, an empty one dim. The screen says what happened.
- **SHIFT + STOP** clears the canvas (saved paintings are not touched).

The canvas stays until the Fire loses power; saved paintings are kept in flash (40 bytes each, save kinds 57-60) and
survive the save area's clean-up. The knobs do nothing here.
Paintings saved by v0.37-v0.50 are converted (v0.51): each colour becomes the one of the same name, peach becomes pink and
brown becomes amber.

## UNIVERSAL mode (v0.31)

**Press DRUM twice** for UNIVERSAL (v0.51; it was PERFORM twice in v0.40-v0.50): the Fire as a general MIDI controller.
DRUM again goes back to the groups; the other mode buttons leave it, and DRUM brings you back to it. DRUM's light blinks.
The sequencer keeps running underneath. Everything is **stored on the Fire**, so it works with no Pi (e.g. through the
Kenton USB host). The [page editor](../../page-editor/README.md) sets pages up from Chrome or Edge on any computer, and so does the ORC's web page
(host commands 10-15); the Fire can edit them too.

- **8 pages**, GRID < > (the screen shows `Univ P3/8` and the page's name; v0.49: a page change shows the page's
  number big for a moment, with its name). A page never set up is empty: nothing
  plays, nothing starts by itself.
- **Pads:** each of the 64 can be a note, a note latch, a CC hold (on value, off value on release), a CC toggle, a CC
  press (on value only) or a program change, on any channel, in a colour. Dim = idle, bright = held or latched on.
  A pad can have a **second assignment played while SHIFT is held** (no second assignment: SHIFT plays the first).
- **Knobs:** 4 banks of 4 per page, KNOB MODE steps the bank (CHANNEL / MIXER / USER 1 / USER 2 lights). A knob sends
  a CC or pitch bend; it remembers its value (absolute, 0-127; pitch bend 64 = centre). **Relative** (v0.49): a knob
  can send a relative CC instead, for DAW lists and endless parameters: **rel 64+-** (65 = one click up, 63 = one down,
  also called binary offset / "relative 2" / "64 = 0") or **rel 2s comp** (1 = one up, 127 = one down, also called two's
  complement / "relative 1"); a fast turn sends several clicks in one message. The screen shows the bank's 4 knobs
  with their values (a relative one as `r<CC>`); the one turned last is marked.
- **SELECT** (v0.49) can be a knob of the page too: one per page, set up with ALT + turn SELECT (below). Relative is
  the natural choice there (scrolling lists, presets). A page without one: SELECT does nothing, as before.
- **Not saved:** knob values and latch / toggle states start fresh at power-on (each knob at its start value).
- **Latched notes** always end with exactly the note they started, and they end by themselves when the page changes,
  when you leave UNIVERSAL, when that pad is edited / cleared / copied onto, and when the ORC rewrites the page. Up to
  16 notes can be latched at once (a 17th says `16 latched` and plays nothing). CC toggles keep their state per page
  (nothing hangs on a CC), but start off again when the ORC rewrites the page.
- **Mute buttons** (v0.49; they did nothing before): each of the 4 can be set up like a pad (note, latch, CC hold /
  toggle / press, program change, a SHIFT assignment too). Green = set up, bright = held / latched / toggled on.
  A page that doesn't use them: they stay dark and do nothing.

**Editing on the Fire** (hold ALT; the page editor is the main way, this is for quick changes):

| Do | Gets |
|---|---|
| ALT + tap a pad | edit that pad (it blinks white) and hear it: it plays what it does now. With SHIFT also held: its SHIFT assignment |
| ... knobs 1-4 | 1 type, 2 channel, 3 number (note / CC / program), 4 on value (velocity for notes) |
| ... KNOB MODE | page 2 (CHANNEL / MIXER light = page 1 / 2): knob 1 = the off value (its colour: BROWSER > Paint, see "Colours"). KNOB MODE again = page 1. Not for a SHIFT assignment (it shows the pad's own colour) |
| ... knob 1 to "off" | clear the pad (that layer) |
| ALT + tap it again | play it again with its new settings |
| ALT + hold pad A, tap pad B | copy A to B (the layer A was picked on) |
| ALT + press a mute button | edit that button (v0.49; its light blinks, the screen says `mute btn 2`): knobs as for a pad (its colour is not used) |
| ALT + turn a knob | edit that knob (the first turn picks it): 1 type (none / CC / pitch bend / rel 64+- / rel 2s comp), 2 channel, 3 CC, 4 start value (not for relative) |
| ALT + turn SELECT | edit the page's SELECT knob (v0.49): knobs 1-4 as for a knob; the screen says `SELECT` |
| let ALT go | done. Saved like any edit: 3 s later (AUTOSAVE off: SAVE NOW). Up to 8 edits wait at a time |

**Edits made here vs. the ORC.** The page the ORC writes wins: if it rewrites (or clears) a page that has edits made on
the Fire and not saved yet, those edits are dropped and the screen says `edits replaced`. And if unsaved edits can no
longer fit the budget when it is time to save them (only possible when the ORC made other pages bigger meanwhile),
they are dropped and the screen says `edits dropped`; they never stay waiting with no way to save them. While the ORC
writes a page, its new size is already counted, so an edit here that would not fit says `pages full` at once.

**Why a budget.** The pages live only in flash (RAM has no room for them). When the save area fills up it is erased
and rewritten (only while stopped); for that moment the pages have to sit in RAM, in the undo buffers and the MIDI
batch buffer. So all 8 pages together are kept within 4096 bytes (`14` reports it; the Fire refuses an edit with
"pages full"). A page's size = 9 + 6 per assigned pad / layer / knob. A clean-up drops the undo history if any page
exists. Rolling back to a firmware older than v0.31 keeps the pages until its first clean-up, then they are gone.

## The screen

(v0.15 redesign: the screen is mostly pictures now.)

- **Line 1:** pattern (and the queued one, e.g. `PAT 3>4`), then the tempo. A `*` in
  the corner means there are unsaved changes.
- **Line 2:** a PLAY / STOP icon, what you're looking at (`P1/8` = step page 1 of 8, the 128-step maximum; it is the step page, not a pattern number, `FADERS`,
  `NOTE`, `DRUM`, `T2 #5`), the last action (a new length, a knob's CC; cut to fit), `sw58` only
  when swing isn't 50, and `out` / `ext` when the clock isn't internal. While you hold a step, velocity and knob
  page take the place of the swing and clock labels. Release the pad to see those labels again.
- **The step view:** the 4 visible tracks, one row each: a dot per step (small = off, bigger dot on
  every 4th, a small box = soft, a box = normal, a tall box = accent; nothing past the track's end).
  A muted track's steps are outlines and it shows `M`. A pair of lines marks the step each track just
  played, **per track**, so tracks of different lengths each show their own place.
- **Faders:** a bar and the value per fader (`F1 CC7 [=====   ] 100`).
- **Holding a step**, page 1: ratchet as four boxes, chance as a bar, the melodic note and signed timing.
  Page 2 shows the gate percentage, TIE or SLIDE. Page 2 and holding a mute button are still text.
- **Tempo and swing** pop up as a big number for a second after you change them (SHIFT + SELECT for
  tempo, knob 1 for swing), with a bar, then the normal screen returns.

## MIDI

- **Out:** each track's note on its channel (default channel 10), at the step's velocity (soft 60 / normal 100 /
  accent 127, or the step's own 1-127, v0.40), the step's
  gate (default half a step; each ratchet hit gets its share). Locks send their CC first. With clock
  out on: start, continue, stop and 24 clocks per beat, locked to the steps.
- **In:** if the host sends MIDI clock, the sequencer follows it (start, continue, stop, 6 clocks per
  step) and PLAY is disabled meanwhile. Swing also applies to external clock, and gates / ratchets
  follow the host's tempo.
- **Recording notes from outside (v0.39m):** with **REC** on and the sequencer playing, notes that arrive on `FLAME seq`
  (a keyboard, a pad controller, a DAW's MIDI track sent to the Fire) are recorded exactly as if you had played them on
  the pads, at the nearest step. Where a note lands, by its **channel** and **note**:
  1. a drum track (T1-T24) already set to that note on that channel;
  2. else the melodic track on that channel (the NOTE keyboard's track first; by default M1-M8 = channels 1-8), as its
     note; notes arriving together form a chord (up to 4, v0.43);
  3. else the first **empty** drum track takes that note and channel (the screen shows e.g. `rec>T5`). `no track` =
     every drum track is in use.

  So a General MIDI drum controller on channel 10 lands one sound per track out of the box: T1-T16 already default to
  channel 10 with the usual GM notes (kick 36 on T1, snare 38 on T2, closed hat 42 on T3 ...), and any other note takes
  the next empty track.

  The velocity picks the level: below 80 soft, below 114 normal, else accent. A melodic note's note-off (or a note-on
  with velocity 0) sets how long it sounds (v0.49, see "Recording what you play"); drum notes use only the note-on. No CCs or pitch bend
  are recorded, nothing is played or echoed back (the sender sounds its own notes), and with REC off incoming notes
  are ignored as before. Notes on `FLAME DAW` are never recorded. The REC take is one undo (SHIFT + REC), the same as the pads.

## Saving

Everything (steps, lengths, patterns, tempo, swing, mutes, track notes and channels, clock out) is
saved automatically **3 seconds after the last lasting change**, in the background, without
disturbing playback. Saves survive unplugging and firmware updates.

Moving around (switching patterns, muting, changing octave or the keyboard's track, song on/off) and
**playing live** (tempo, swing, clock out, hits you record with REC) don't start a save by
themselves (v0.15): they're remembered and written with the next real change, and **when you press
STOP** if anything is waiting. **While stopped** (v0.17), such a change (a tempo set before pressing PLAY,
a bar look picked in the menu) is saved **20 seconds after the last one**, so
it can't be lost to unplugging; the `*` shows until then. Editing steps, step settings, song, track notes / channels, colours and
fader setup still saves 3 seconds after the last change.

**AUTOSAVE off** (BROWSER menu): nothing saves by itself; the `*` stays on until **Save now**. The
setting itself is always saved.

Now and then the save area gets tidied: **only while stopped**, the Fire freezes for a second or
two, then carries on. Nothing is lost. Since v0.10 saves are small, so this is rare.

**Room for steps:** all patterns share 24 KB of step memory: about 6,000 lit drum steps (4 bytes each) or 3,000
melodic ones (8 bytes each), a little less for every track in use (16 bytes per track per pattern).
BROWSER > Memory shows what is left. If it's
ever full, the screen shows **FULL** and the new step isn't added (nothing else changes). Patterns
count at the larger of their current and their last saved size, so whatever is saved always fits back
in after a power cut.

## The BROWSER menu, the host protocol (v0.15, 2026-10-13; updated for v0.39)

### The BROWSER menu
Press **BROWSER** (it lights). **SELECT** turns to move, **pushing SELECT** opens an item to change
(turn) and confirms; BROWSER backs out. PLAY / STOP still work.

The top page, in order: **Quantize** (v0.49), **Autosave**, **Save now**, **Host mode**, **MCU/HUI/DAW**, **Paint**, **DAW protocol**,
**Start as**, **Playing >**, **Note Map >**, **Knobs >**, **Display >**, **Memory >**, **Shortcuts >**, **About >**. Pushing SELECT on an item with
`>` opens its page; BROWSER goes back up one page (landing on the row you came from), and closes the menu from the
top page.

| Item | What it does |
|---|---|
| **Quantize** (v0.49) | ON / OFF: REC lands notes on the nearest step, or where you played them (see "Recording what you play"). The first row, so it is one press away. |
| **Autosave** | ON / OFF (see Saving). |
| **Host mode** | v0.49b (was ORC mode): software on port 3 takes the pads, buttons, knobs, SELECT, lights and screen as a stock Fire's; the sequencer keeps playing. PATTERN/SONG or SHIFT + BROWSER comes back. See "Host mode". |
| **MCU/HUI/DAW** | v0.36: **DAW mode**, the Fire as a Mackie Control / HUI surface for a computer (see "DAW mode"). PATTERN/SONG or SHIFT + BROWSER comes back. |
| **Paint** | v0.37: **PAINT mode** (see "PAINT mode"). SHIFT + BROWSER comes back. |
| **DAW protocol** | v0.36: auto / MCU / HUI, for DAW mode. Saved. |
| **Start as** | v0.39f: **FLAME** or **FL Studio** (see "FL Studio mode"). Changing it restarts the Fire. Saved. |
| **Playing >** | **Tempo** (SHIFT = steps of 10), **Swing**, **Clock out** on / off: the same values SHIFT + SELECT, knob 1 and SHIFT + PLAY change. **Pad velocity** (v0.42): the velocity live pads play at (100 out of the box). **Pad release** (v0.28; off / 10 / 20 / 30 / 40 / 60 ms, default 20): how long a pad you play live (NOTE, CHORD, DRUM, UNIVERSAL) must stay up before its release counts. A pad that flickers as you land on it or roll off it no longer plays a second hit; back down sooner = the same hit. The press itself is never delayed. Raise it if hits still double, lower it for very fast repeats on one pad. |
| **Note Map > Root Note** | Push SELECT, turn to choose the starting note and octave (MIDI 1–127), then push again. Each time BROWSER opens, this starts at T1's note, or C2 if T1 sends CC. Choosing a root only stages it for the next map. |
| **Note Map > Map Chromatic** | Push SELECT to assign T1–T24 in semitones from Root Note (e.g. C2, C#2, D2…). |
| **Note Map > Map Major** | Push SELECT to assign T1–T24 up the major scale (e.g. D2, E2, F#2…). Both maps change track notes across all patterns immediately. MIDI channels and melodic tracks keep their settings. CC tracks keep their numbers and occupy their position in the scale. If any note exceeds 127, the whole change is cancelled and the screen shows “Root too high”. |
| **Knobs >** | **Section** (step / note / drum; the MPC section went with the MPC remote in v0.40; it opens on the one the pads are in), **Bank** (that section's current one; same as KNOB MODE), **Knob** 1-4 to set up, then what it **Sends** (swing, tempo, CC 1-127; SHIFT = steps of 10), its **Channel**, its **Mode** (relative / absolute). |
| **Display >** | **Beat marks** on / off (a new Fire starts with them off since v0.51a; an update keeps what yours shows), their **Colour** (blue, white, red, green, yellow, purple, cyan) and **Spacing**: every beat (4 steps), every bar (16), or beat+bar (the bar mark brighter). They use the pads' lowest brightness. |
| **About >** (v0.35) | Read-only, for bug reports (take a photo of it): **Version** (the release, e.g. v0.35b), **Build** (the build id, the same as `ORCBUILD` in the image), then the crash on record: **Crash** (none, HardFault, watchdog, TIM4 slip ...), **In** (what the Fire was doing: screen, buttons, saving ...), **PC** / **LR** (the two addresses that, with the build, say where in the code; v0.35b: these six fill the first screen, so one photo is a whole report), **Crashes** (how many since the record was last cleared), **Uptime** (how long it had run when it crashed), and **Misreads** (the TIM4 one-bit misread counter, live). The record is the one read at power-on; host `06 01` clears it. |
| **Memory >** (v0.26) | Read-only: **Drum steps left**, **Note steps left** and **Memory used**: how many more lit steps still fit in the pool all 32 patterns share before the screen says FULL (a drum step takes 5 bytes, a melodic step 11 (v0.49; 4 and 8 before), and since v0.39s the first step on a track also takes 16 bytes for that track's list of lit steps, so the counts are for steps on tracks already in use; a pattern counts as the larger of what it holds now and what is saved). |
| **Shortcuts >** | read-only cheat sheets: Steps, Hold a step, Hold a mute btn, Patterns, PAT/SONG, Playing, Note mode, Drum mode, Faders, Knobs. SELECT scrolls, BROWSER goes back. |
| **Save now** | writes anything waiting; says `saving...` or `nothing new`. |

**Gone:** the light shows (v0.31r: PLASMA, SPARKLE ... WAVE, TRACKS, the scrolling text, CYCLE, the light speed, Idle
start), then the **Pi VU** bars and the **ORC pads** page (v0.36, to make room for DAW mode). The saved settings keep
their layout (the old bytes are simply unused), so nothing in the save area changes meaning.

### The host protocol (a computer or the Pi -> the Fire)
SysEx on the **first** port (`FLAME seq`), id `7D` (non-commercial), then `ORC` (`4F 52 43`) and a command. Most of it
is for the ORC; `00`, `06`, `07` and `08` are useful to anyone (the crash readout for bug reports uses `06` / `08`).

| Command | Data | Meaning |
|---|---|---|
| `00` | | hello: the Fire replies `F0 7D 4F 52 43 00 <version> F7` (the version list is under this table) |
| `01` `02` | | **gone since v0.36** (the Pi VU levels and on / off): ignored like any unknown command |
| `03` `04` `05` | | **gone since v0.31r** (light speed, a show, scrolling text): ignored like any unknown command |
| `06` | optional `01` | the last crash on record: the Fire answers with a 91-byte record, version 3 (cause, main-loop stage, PC, LR, status registers, uptime, build id, SP, stack low point, the TIM4 check's note; see `crash.h`, decode with `host_crash.py`; version 2 = 61 bytes without the TIM4 note, version 1 = 46 bytes, no build/stack); `06 01` also clears it |
| `07` | | status (read only, v0.17): the Fire answers `F0 7D 4F 52 43 07` + 16 bytes: lights on, showing (mode, 127 = none; since v0.31r always 13 = the bars when on), host bars, host-started, pinned (always 0 since v0.31r), unsaved (`*`), lazy save armed, settings saves since boot (mod 128), playing, external play, Show setting + speed (the saved bytes, unused since v0.31r), menu open, frames drawn (mod 128), and the deepest stack use since boot in bytes (2 bytes, high 7 bits first); since v0.19 the surface on + its channel; **since v0.31 the longest main-loop pass in microseconds** (2 bytes, high 7 bits first, 16383 = that or more; a clean-up while stopped takes ~1-2 s and shows as 16383): `07 01` answers the same and then starts the measurement over. `fire_live_test.py` uses it. |
| `08` | | the stack around the last fault (read only, v0.17c): `F0 7D 4F 52 43 08 01 <valid> <base: 5 bytes> <64 words x 5 bytes> F7` (332 bytes of data). Decode with `host_crash.py`. |
| `09` | `<address: 5 bytes>` | read one 32-bit word (v0.17d, for debugging): answered `F0 7D 4F 52 43 09 <the address as sent> <value: 5 bytes> 00 F7`. An address that isn't RAM, flash or a register faults (the Fire restarts with a crash record). |
| `0A` `0B` | | **gone since v0.36** (the ORC pads page's colours and on / off): ignored. `0C` (its pad presses, Fire -> ORC) is never sent. |
| `0D` | `<n 0-31>` | **queue a pattern** (v0.30, for the ORC's scenes): exactly what PATTERN up / down and the pattern picker do. Playing (own or external clock): pattern n starts at the next bar (the PATTERN light blinks, the screen shows `>n`); n = the pattern already playing clears the queue. Stopped: it switches at once. In song mode n is a song SLOT instead: the song jumps there at the bar. (v0.42-v0.44 had no song mode; it is back since v0.45.) It ends a chain. The Fire answers `F0 7D 4F 52 43 0D <ok 0/1> <current pattern 0-31> <queued: pattern or slot, 127 = none> <song mode 0/1> F7`. |
| `0E` | `0` / `1` | **bar messages** off / on (v0.30). Off at power-on: nothing is sent until the host asks. |
| `0F` | **Fire -> ORC** (v0.30, while `0E 01`): `<pattern 0-31> <song slot, 127 = no song> <bar 0-127>` | a bar starts (step 0, 16, 32 ... while playing, own clock or external): sent right after that step's notes, the pattern = the one now playing (after a queued switch). The bar count runs from the start (0) and wraps at 128; a CONTINUE mid-bar sends nothing until the next bar. |

| `10` | `<page 0-7> <len hi> <len lo>` | **UNIVERSAL page write, begin** (v0.31). `len` = the page's size in bytes (9 + 6 x entries, 9-927 (873 before v0.49); 14 bits, high 7 first). Answer: `F0 7D 4F 52 43 10 <result> <page> <done hi> <done lo> F7` (all writes answer in this shape; done = bytes in flash so far). A begin during an unfinished write restarts it (the old one never counts). |
| `11` | `<offset hi> <offset lo> <1-24 bytes>` | the next chunk: offset = the bytes sent so far (chunks go in order), 24 bytes each except the last. Answered (`11 <result> ...`) once the chunk is IN FLASH: send the next one after the answer. |
| `12` | `<sum hi> <sum lo>` | commit: sum = every byte of the page added up, 14 bits. The Fire checks the page in flash (sum + every field, see below) and only then makes it count; answered `12 0 ...` when it does. A wrong sum / bad page: answered 4 / 5, the page never counts, the old one stays. |
| `13` | `<page> <offset hi> <offset lo>` | read a page AS THE FIRE PLAYS IT (edits made on the Fire not saved yet included): `F0 7D 4F 52 43 13 <result> <page> <len hi> <len lo> <offset hi> <offset lo> <up to 24 bytes> F7`. A page never written reads as the 9-byte empty page. |
| `14` | | the page list: `F0 7D 4F 52 43 14 <8 pages> <budget hi> <budget lo> <used hi> <used lo> <page being written, 127 = none> <current page> <UNIVERSAL showing 0/1>` then for each page 0-7: `<len hi> <len lo> <sum hi> <sum lo> <name: 8 bytes>`, `F7`. |
| `15` | `<page>` | clear a page (write the empty page); answered `15 <result> ...` when it counts. |
| `16` | nothing, or `<offset hi> <offset lo>` then 1-14 bytes as `<bit 7> <low 7 bits>` | **the settings** (v0.51a): writes bytes of the Fire's settings (main.c `global_t`: only ever longer, a field never moves). The songs, the current pattern and the menu's own settings (Autosave, Start as ...) can't be written: those bytes are skipped. Values that could do harm are put right, and it is saved like an edit made on the Fire (Autosave off: when you save). Always answered `F0 7D 4F 52 43 16 <address: 5 bytes> <length: 5 bytes> F7` = where they are, to read them with `09`. Not in FL Studio mode. |
| `17` | nothing; or `<offset hi> <offset lo>` then 1-14 bytes as `<bit 7> <low 7 bits>`; or `<pattern 0-31> <length hi> <length lo>` | **a whole pattern** (v0.52), as its save record (`steps.h`, v3): send it in pieces from offset 0, then the third form loads it. Always answered `17 <1 = done, 0 = refused> <3 addresses, 5 x 7 bits, low first>`: where the patterns' offsets, steps and lengths are, to read them with `09`. SHIFT + REC takes a loaded pattern back. Refused (nothing changes): damaged, over 1536 bytes, no room, or a step was edited on the Fire meanwhile |
| `1A`-`1E` | (gone in v0.51) | the Pi's DAW page (v0.31d-v0.50). Ignored. |
| `20` | `<sub> ...` | **remote input** (v0.31r, for troubleshooting: `fire_press.py` plays the Fire from the Pi). `20 00 01` arms it (and keeps it alive), `20 00 00` disarms (every input it holds is released); `20 01 <input 0-87> <1 press / 0 release>` (the input numbers of `fire_map.h`: pads 0-63, buttons 64-87); `20 02 <0-3 knob, 4 SELECT> <1 clockwise / 0 back> <detents 1-127>`; `20 03` releases everything it holds. Every one is answered `F0 7D 4F 52 43 20 <sub> <result: 0 ok, 1 not armed, 2 bad, 3 full> <armed 0/1> F7`. **Off at power-on**; armed, it ends by itself 5 s after the last `20` (a dead script can't leave SHIFT held). The presses and turns go through exactly the code real ones do (SHIFT held from the Pi lights SHIFT and does what a held SHIFT does); only the button scan itself is skipped. At most 7 inputs can be held from the host at once. |
| `21` | `0` / `1` / `2` | **Host mode** (v0.33 as ORC mode) off / on / "still here". Always answered `F0 7D 4F 52 43 21 <0|1> F7` (the state now); the Fire sends the same frame by itself whenever the state changes (the menu, SHIFT + BROWSER, the 5 s quiet timeout). A host that sent `21` (on, or "still here") must then send one at least every 5 s; host mode entered from the menu with no `21` is never timed out (v0.49b). |
| `22` / `23` | (gone in v0.49b) | v0.33-v0.49a sent the presses / turns in ORC mode as these. Host mode sends Akai's own notes / CCs on port 3 instead. |
| `24` | `<10-30>` | host mode's pad colour curve x 10 (v0.33): 10 = straight, 20 = squared (power-on), 30 = cubed. Not saved; applies to colours sent after it. No answer. |
| `25` | (gone in v0.52a) | v0.34-v0.52: a tuning tool for host mode's short LED slot. The Fire sets that by itself. Ignored. |
| Akai `65` / `0E` | as Akai's firmware takes them | **on port 3, only in host mode** (v0.49b; v0.33-v0.49a on port 1), and on port 1 in FL Studio mode: `F0 47 7F 43 65 <len hi> <len lo> {pad, R, G, B}... F7` pad colours (0-127 each), `F0 47 7F 43 0E <len hi> <len lo> <band0> <band1> <col0> <col1> <bits> F7` a screen bitmap (Akai's 7-bit packing, any window). Any length (they do not go through the 40-byte command buffer). The button lights come as Akai's CCs on port 3 too. Ignored outside host / FL Studio mode. |

A whole frame longer than 40 bytes is dropped, as for every command.

**Results:** 0 OK, 1 bad arguments, 2 busy (another write or a save is running: retry in ~50 ms), 3 out of order (no write begun, a wrong offset, a commit before the last chunk), 4 wrong sum, 5 bad page, 6 full (all pages together over the budget), 7 no room while playing (the save area needs its clean-up: stop the Fire and retry), 8 a flash write failed. A write with no chunk / commit for 3 s is dropped.

**The page format** (every byte 7-bit, exactly what is stored): `[0]` version 1, `[1-8]` name (ASCII 32-126, spaces = none), then entries of 6 bytes, in any order, one per pad + layer and one per knob:
- pad: `<pad 0-63> <layer (0 base, 1 SHIFT) + colour x 2 (0-15 the fader colours, 16 grey)> <type x 16 + channel 0-15> <number> <on value> <off value>`. Types: 1 note (velocity = on value; off on release), 2 note latch (on / off on alternate presses), 3 CC hold (on value, off value on release), 4 CC toggle (on value / off value on alternate presses), 5 CC press (on value on press only: the old /control CC), 6 program change (number).
- mute button (v0.49): `<81 + button 0-3>` then exactly a pad's bytes (layer, colour, type, channel, number, on, off).
- knob: `<64 + slot 0-15 (bank x 4 + knob), 80 = SELECT (v0.49)> <type 1 CC / 2 pitch bend / 3 relative 64+- / 4 relative two's complement (v0.49)> <channel 0-15> <CC> <start value> <0>`.

A pad or knob with no entry does nothing; pads are numbered `row x 16 + column` from the top left. The budget (all 8 pages together) is 4096 bytes: 8 pages of 64 pads + 16 knobs take 3912, the rest is room for ~30 SHIFT assignments. (Why a budget: see "UNIVERSAL mode".)

The hello's version: 1 up to v0.29, **2** in v0.30 (`0D` / `0E` / `0F`), **3** in v0.31-v0.31c (the UNIVERSAL pages, `10`-`15`),
**5** since v0.31d (the DAW page, `1A`-`1E`; 4 belonged to the rolled-back v0.32 and is never used); **6** since v0.31f (14-bit DAW levels, `1E <dir> <count>`). A host that sees 6 speaks the current DAW page. **7** since v0.31r (`20` remote input; `03`-`05` gone). **8** since v0.33 (`21`-`24` ORC mode). **9** since v0.34 (`25`); still 9 in v0.47 (v0.36 only dropped commands). **11** since v0.51 (`1A`-`1E` gone). **10** since v0.49b (host mode on port 3, `22` / `23` gone). **13** in v0.52 (`17`). **14** in v0.52a: every command here also works on port 3, in and out of host mode, and is answered on the port it came on, so a host needs only port 3 and port 1 stays free for the sequencer's notes and clock; `25` gone.

**Senders (on the Pi, `~/fire_fw/`):**
- `fire_press.py` plays the Fire remotely (command `20`, v0.31r): see `20` above. (`host_text.py`, command 05, went with the shows.)
- `host_crash.py` reads and decodes the crash record (`06` / `08`), see Crashes.
- `host_vu.py` (the Pi VU sender, service `orc1-firevu`) is retired: the firmware ignores its `01` / `02` since v0.36.

### Crashes (since 2026-10-13)
**If your Fire crashes** (it goes dark and restarts by itself, or ends up dark in update mode): open **BROWSER >
About** and take a photo of the first screen. Version, Build, Crash, In, PC and LR together say where in the code it
happened. Put the photo in a bug report (see the README). **Since v0.39 the last crash survives unplugging**, so there
is no hurry: unplug, take the Fire home, photograph About later. If the Fire is stuck dark in update mode (3 crashes in
a row), run Install again (keep your patterns), then look at About.

On 2026-10-13 at 21:00 the Fire fell into DFU (update mode) 63 minutes after a flash, with no sign of why: every fault
handler just rebooted to DFU. Now a **fault or a watchdog reset is recorded and the Fire restarts itself** in 2-5 s:
- The record lives in the RTC backup registers (they survive a reset): the cause (HardFault / MemManage / BusFault /
  UsageFault / watchdog = a hang), the PC and LR, the fault status registers and fault address, the uptime, and which
  stage of the main loop was running (USB + MIDI, sequencer, queues, input events, gates, flash saver, lights, knobs,
  paint, render + OLED, loop tail, start-up).
- The header's status slot shows `FAULT RST` or `WDOG RST` after a restart.
- **v0.39: the record is also kept in flash** (save kind 61, 64 bytes), because the backup registers do not survive a
  power-off (the Fire has no backup battery). At boot, a crash in the registers that flash does not hold yet is copied
  there (on its own, at a quiet moment, even with AUTOSAVE off); with nothing in the registers, the flash copy is the
  crash on record (About, `06`). `06 01` clears both. A boot with no crash writes nothing. The stack snapshot (`08`)
  stays RAM-only: it is lost at power-off.
- **A crash loop still falls back to DFU:** 3 crashes in a row, each within 30 s of booting, leave it in update mode so a
  bad image can be replaced without a debugger.
- Read it with `python3 host_crash.py [--elf fireseq.elf]` (the PC becomes a source line); `--clear` clears it. The
  ORC also saves any new crash the Fire reports when it connects.
- Proven on the real chip with a bench build (`crash_bench.py`: a bus fault, a hang, an undefined instruction, then the
  crash-loop fallback, 15/15). The bench hook (`7E`) is compiled out of the shipped image (`#ifdef CRASH_TEST`).
- A watchdog hang cannot say WHERE it hung (nobody was running), only which stage: that is why the stage markers exist.
- **Since v0.17 (2026-10-14) a record also says:**
  - the **build** that crashed. The id is a hash of the sources (`ORCBUILD=xxxxxxxx` in the image). `host_crash.py --elf`
    refuses to turn addresses into source lines against an ELF of another build, because those lines would be wrong.
  - the **stack pointer** at the fault, and the **deepest the stack has reached** since boot (the free RAM is painted at
    boot; a watchdog record reads the previous run's paint). Normal use measured 1,316 of ~16 KB.
  - a new cause, **stack smash**: the firmware is built with `-fstack-protector-strong`, so a function whose local buffer
    overruns is caught when it returns, and its PC names that function (proven on the chip with bench hook `7E 03`).
  The reply to `06` is now version 2 (61 bytes); hosts accept version 1 (46 bytes) too.
- **Since v0.17c (2026-10-14):**
  - **RAM is execute-never** (one MPU region). A jump into RAM (a smashed return address or function pointer) faults
    on its first instruction as a MemManage fault, with PC = the RAM address and **LR = the line that jumped**. Proven
    with bench hook `7E 04`: "LR -> host_cmd @ main.c:1952".
  - **The stack around the fault is kept** (64 words from the exception frame up, in RAM that a reset doesn't clear)
    and read with host command `08`. `host_crash.py` prints it and turns the words that look like return addresses
    into source lines (a likely call chain; leftovers of earlier calls can appear too). `--clear` reads first, then clears.
  - The description says **what was running** (main loop, USB interrupt, LED-chain interrupt ...) from the xPSR.
  - `render`, `draw_*`, `host_cmd`, `midi_*`, `handle_events`, `paint` are real functions now (`noinline`). Inlined into
    `main()`, which never returns, their canaries were never checked (found by the crash hunt).
- **2026-10-13 22:09, on v0.17 (build without these): a real crash, caught and restarted in 2 s:** HardFault, *invalid
  state*, PC `0x00000030`, LR `0x2000fd4f` (an address inside the stack), stage render + OLED, 486 s up, ~30 s into
  idle PI VU bars from `orc1-firevu`. That is the look of a smashed return address, and the conditions match the
  unexplained 21:00 DFU of the day before. Not found yet: the canaries above are there to name it next time.

## v0.14: 32 patterns with colours (2026-10-07)

Patterns 1-8 are the ones you had; 9-32 start empty. Empty patterns show grey everywhere (picker,
song editor) until they get steps. Each pattern's colour is saved; a copy (ALT + PATTERN) takes the
source's colour. Empty patterns take no room in the save area.

## v0.12: fixes from a code review (2026-10-07)

Three reviewers read everything since v0.7; every finding was checked against the code, and each fix
has a test that fails without it.

- Saving: a save cancelled at just the wrong moment could leave a gap that hid later saves after a
  reboot (now impossible, and the boot scan also looks past any gap); cancelled saves are queued again;
  the settings save works from a copy; in song mode the current pattern is remembered; the watchdog gets
  its long timeout before a tidy-up erase; a saved set of patterns always fits back in at boot.
- Playing: external clock + turning swing can no longer skip or double a step; REC lands on the
  nearest step by sound (swing) and in the right pattern at a bar change; ties end on a pattern change
  or after a loop; gates and ratchets follow the host's tempo and fit swung steps.
- Controls: a held step or row stays tied to what you pressed; chord recording starts fresh after STOP;
  ALT + PATTERN in song mode only copies; two NOTE pads on one note; screen text fits.

## Getting back to Akai's firmware

With the installer from the release page: **Restore original Akai firmware** (`.bat` on Windows, `.command` on macOS /
Linux) puts back the copy of Akai's firmware that Install saved from your Fire the first time. From the owner's Pi:
`~/fire_fw/fw/fire_flash.sh stock` (see `fw/DEVELOPER.md`). Saved patterns stay in their own flash area and come back
if this firmware is flashed again (Restore clears them, after saving them in a backup).
