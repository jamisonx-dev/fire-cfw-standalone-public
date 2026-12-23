"""Read the 8 UNIVERSAL pages off a real Fire over MIDI (reads only) and save them: py tests/fire_backup.py <out.json>
The raw bytes, exactly as stored."""
import json
import sys
import time

import mido

HDR = [0x7D, 0x4F, 0x52, 0x43]
pick = lambda ns: next(n for n in ns if n.rsplit(" ", 1)[0] in ("FLAME", "FLAME seq"))


def ask(i, o, *frame):
    for _ in i.iter_pending():
        pass
    o.send(mido.Message("sysex", data=HDR + list(frame)))
    end = time.time() + 2.5
    while time.time() < end:
        for m in i.iter_pending():
            if m.type == "sysex" and list(m.data[:5]) == HDR + [frame[0]]:
                return list(m.data)
        time.sleep(0.001)
    sys.exit("the Fire did not answer")


def main(out):
    with mido.open_input(pick(mido.get_input_names())) as i, mido.open_output(pick(mido.get_output_names())) as o:
        ver, raw = ask(i, o, 0)[5], []
        for p in range(8):
            got, total = [], None
            while total is None or len(got) < total:
                d = ask(i, o, 0x13, p, len(got) >> 7, len(got) & 127)
                assert d[5] == 0 and d[6] == p, d[:11]
                total = d[7] << 7 | d[8]
                got += d[11:]
            raw.append(got)
    json.dump({"hello": ver, "raw": raw}, open(out, "w"))
    print("hello version", ver)
    for p, b in enumerate(raw):
        print(p + 1, repr(bytes(b[1:9]).decode().strip()), (len(b) - 9) // 6, "entries, sum", sum(b) & 0x3FFF)


main(sys.argv[1])
