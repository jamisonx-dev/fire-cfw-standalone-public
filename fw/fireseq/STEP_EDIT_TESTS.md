# STEP editing validation

Compared upstream v0.49c (`3a1983b`) with the firmware sources for build
`9c8bc48d`. See the [control reference](USER_GUIDE.md#step-editing-quick-reference).

## Build and installation

| Check | Result |
|---|---|
| Target | Akai Fire, STM32F401, Arm GNU Toolchain 14.2.Rel1, TinyUSB 0.20.0 |
| App image | 98,304 bytes, including the 16-byte EndOfFlashToken |
| Flash | Data load ends at 0x0801FEE4 (exclusive). Token starts at 0x0801FFF0. 268 bytes free. |
| GNU size | 97,864 bytes text, 172 data, 50,040 bss |
| Upgrade | Installed with the keep-patterns option. Two full reads matched before writing. |
| Readback | The app matched the new binary. The bootloader/settings and saved pattern regions matched the backup. |
| OLED | The tester confirmed the velocity value was visible on the Fire after installing 9c8bc48d. |
| MPC | The tester confirmed normal operation over USB on MPC 3.11 with the previous build ebbdc94c. |

### Held step display

Clock and swing labels could leave no space for velocity. Hold a lit step
and turn SELECT to see its velocity. Release it to restore the labels.
Two framebuffer checks compare the entire header with the expected pixels
for `T24 #128 v127 pg1` (external clock) and `16 sel v100-127 pg2` (clock
out), both at 58% swing. This change used 8 additional flash bytes.

The build used a temporary macOS Makefile adaptation. The host used BSD md5 and
stat, included TinyUSB 0.20.0's separate device/usbd_control.c, and omitted the
toolchain's unavailable libssp linkage via a local specs file. The firmware
provides its own stack guard and failure handler. Stack protection stayed enabled.
The checked-in Makefile targets the Pi environment described in the
[developer guide](../DEVELOPER.md). Flash headroom depends on the compiler and USB sources.

The macOS installer used a local serial filter in addition to the STM32 DFU ID.
Only the device ID filter is in the public script. No device dumps or binaries
are part of this change. Shell syntax passed with `sh -n installer/files/fire_tool.sh`.

## Host suites

Ran `sh run_tests.sh` from separate copies of `fw/fireseq` on macOS arm64 with
Apple Clang 16.0.0. Both revisions returned nonzero. Each had 14 passing suites,
three failing suites and two skipped conversion runs. The optional mutation
suites were not run.

| Suite | Upstream | Branch |
|---|---:|---:|
| Playback | 56 pass | 62 pass |
| Wiring | 305 pass | 311 pass |
| Menu rendering | All rows fit | 153 items on 18 pages, all fit |
| Screens | 23 pass | 25 pass |
| Controls / crash / remote | 195 / 54 / 47 pass | Same |
| LED patterns / host mode / DAW | 11 / 38 / 74 pass | Same |
| Paint / keys / host VU | 21 / 38 / 135 pass | Same |
| Compaction | 17 pass, 8 skipped | Same |
| Conversion | Two private dumps unavailable | Same |
| UNIVERSAL / steps / store2 | Fail | Fail |

### Failure investigation

Separate diagnostic runs changed only temporary test fixtures. The original
failures remain reproducible in the checked-in suite.

- **uni_test** trapped under the bounds check. The test helper reads eight
  characters even for the shorter string "full". Stopping at the terminator
  let all 67 checks pass.
- **steps_test** failed the record-size compatibility check after randomized
  operations left insufficient room. The first rejected load needed
  23,705 − 454 + 1,417 = 24,668 bytes in a 24,576-byte pool. Clearing unrelated
  test patterns and their reference data before that check yielded 37 passes.
- **store2_test** failed eight checks. The test fill helper writes 2,064 bytes
  into several smaller buffers. Passing each buffer's actual size yielded 52 passes.

## Supplemental checks

Temporary host harnesses exercised the firmware functions with simulated
inputs. These checks were separate from the standard test runner.

- Checked early and late playback, simultaneous ±64 hits, four-note chords,
  CC, locks, swing, timer wrap, saved records, pattern switches and simulated
  external clock. Checked that a hit played early was skipped at its boundary.
- Exercised all 32 tracks with hits at indices 0, 17 and 127. Verified shared
  travel limits, unrelated pattern and track isolation, empty rows, loose
  recordings, chord preservation and undo/redo.
- Verified row release after an edit, plain mute taps, volume limits, CC
  exclusion and knob 4 mode selection through SHIFT changes.
- Checked 1,016 mapping cases covering 127 roots, two scales and four CC
  masks. An invalid destination cancelled the entire map.
- Compared audition velocity with playback scaling for 16,256 velocity/volume
  pairs. Checked rapid pitch changes, disabled audition, CC exclusion, ties,
  overlapping sequencer notes, timer wrap and a full regular note-off queue.

## Hardware coverage and repeatable checks

On the earlier build 9c207c87, the Mac received channel 1 Note On/Off pairs
at pitches 39 and 38, velocity 100, after a row + knob 2 turn and return.
A silent drum row sent CC 37 instead of a note. The final build moves CC
selection behind SHIFT. Existing CC assignments are preserved.

To repeat on the final build, use a spare pattern and back up global note
assignments first.

1. Put a drum hit on step 1 and another on step 2. Set step 2 to +45.
   Hold the row and turn knob 4 right. Expect the row to stop at +19 with
   offsets +19 and +64. Release and press SHIFT + REC to restore both.
2. Turn knob 4 with the row held, then add SHIFT mid-turn. The type should
   stay unchanged. Release the row and hold it with SHIFT before turning
   right for CC or left for notes. Confirm the result in a MIDI monitor.
3. Push SELECT to enable audition. Change pitch with row + knob 2 and
   velocity with step + SELECT. Verify the note and channel, the short
   Note Off and silent deletion. Repeat during playback.
4. Test a chord and a CC lock across the loop boundary with internal clock,
   then with external MIDI Start, Clock and Stop. Check for missing and
   duplicate notes. At 120 BPM, 64 units equal 62.5 ms.
5. Save, restart and check signed offsets. Test Note Map with MIDI 36 as
   the root and verify that CC numbers and channels remain unchanged.

The full checklist, sustained timing under load, and measured external-clock
jitter on the final hardware build remain unverified.
