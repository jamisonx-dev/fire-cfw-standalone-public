"""Import after mido (and orc1_midisafe): listing / opening MIDI ports is tried again when another program's port vanishes
mid-listing (rtmidi raises InvalidPortError then; seen twice in the v0.51 soak, 2026-12-23, with two tools running at once)."""
import time
import mido


def _again(fn):
    def call(*a, **k):
        for n in range(20):
            try:
                return fn(*a, **k)
            except Exception as e:
                if type(e).__name__ != "InvalidPortError" or n == 19: raise
                time.sleep(0.1)
    return call


for _n in ("get_output_names", "get_input_names", "open_output", "open_input"):
    if not getattr(getattr(mido, _n), "_retry", 0):
        _f = _again(getattr(mido, _n)); _f._retry = 1; setattr(mido, _n, _f)
