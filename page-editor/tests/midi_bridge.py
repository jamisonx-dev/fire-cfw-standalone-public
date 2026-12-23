"""stdin / stdout <-> a real Fire, for test_real_fire.js: one SysEx per line, as hex."""
import sys

import mido

pick = lambda ns: next(n for n in ns if n.rsplit(" ", 1)[0] in ("FLAME", "FLAME seq"))


def got(m):
    if m.type == "sysex":
        sys.stdout.write(bytes(m.bytes()).hex() + "\n")
        sys.stdout.flush()


with mido.open_input(pick(mido.get_input_names()), callback=got), mido.open_output(pick(mido.get_output_names())) as o:
    print("ready", flush=True)
    for line in sys.stdin:
        o.send(mido.Message.from_bytes(bytes.fromhex(line)))
