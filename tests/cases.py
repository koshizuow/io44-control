"""The settings the message tests cover, and every message they make, as bytes on the wire.

Each case is a state built from settings.default_state() through the functions the page and the CLI use (presets,
EQ styles, the reverb, the voice effects, the fat channel's values at both ends of their ranges, the mixes, the
blend, mono); settings.writes() turns it into the io44's messages, encoded as io44.device sends them (SetP messages
and the mix messages, sequence number 0). tests/golden.json keeps them as made by a version checked on the device (every
message of the default case, and for each case the number of messages and the SHA-256 of all of them);
tests/test_messages.py makes them again and compares. `python3 -m tests.cases CASE` prints one case's messages, to
compare with an older commit's. Remake the file only for a change meant to change what is sent, and check that
change on the device:
    python3 -m tests.cases > tests/golden.json
"""
import copy
import hashlib
import json
import sys

from io44 import proto, settings as S


def wire(writes: list) -> list:
    out = []
    for w in writes:
        if w[0] == "mprm":
            out.append(proto.mix(0, w[1], [(s, max(-145.0, min(10.0, g))) for s, g in w[2]]).hex())
        else:
            target, index, kind, data, ch = w
            out.append(proto.message(0, "SetP", target, index, kind, data, ch=ch).hex())
    return out


def cases():
    base = S.default_state(gains={"mic1": 34.8, "headset": 20.0, "line": 0.0}, blend=1.0)
    yield "default", base

    def variant(name, change):
        st = copy.deepcopy(base)
        change(st)
        return name, st

    for mic in S.MICS:
        for preset in S.MIC_PRESETS.get(mic, {}):
            yield variant(f"preset {mic} {preset}", lambda st, m=mic, p=preset: S.mic_preset(st["inputs"][m], m, p))
    for style in S.EQ_STYLES:
        yield variant(f"eq style {style}", lambda st, s=style: S.eq_style(st["inputs"]["mic1"], s))
    for section, keys in S.FAT_KEYS.items():
        for key, rng in keys.items():
            ends = (0, 1) if rng is None else rng
            for v in ends:
                def change(st, sec=section, k=key, v=v):
                    ch = st["inputs"]["headset"]
                    ch[sec]["on"] = 1
                    # a band's frequency and width only show with some gain in it
                    if sec == "eq" and k[-2:] in ("_f", "_q"):
                        ch["eq"][k.split("_")[0]] = 3.0
                    ch[sec][k] = S.fat_value(sec, k, v)
                yield variant(f"fat {section} {key} {v}", change)
    for style in S.REVERB_STYLES:
        def change(st, s=style):
            S.reverb_set(st, "style", s)
            S.reverb_set(st, "amount", 0.5)
        yield variant(f"reverb {style}", change)
    for key, (lo, hi) in S.REVERB_KEYS.items():
        for v in (lo, hi):
            yield variant(f"reverb {key} {v}", lambda st, k=key, v=v: S.reverb_set(st, k, v))
    for model in S.VOICE_NAMES:
        def change(st, m=model):
            S.voice_set(st, "model", m)
            S.voice_set(st, "on", 1)
        yield variant(f"voice {S.VOICE_NAMES[model]}", change)
    for blend in (-1.0, -0.5, 0.0, 0.5):
        yield variant(f"blend {blend}", lambda st, b=blend: st.__setitem__("blend", b))
    for bus in S.BUS_KEYS.values():
        yield variant(f"mono {bus}", lambda st, b=bus: st["mono"].__setitem__(b, True))

    def mixed(st):
        st["inputs"]["mic1"].update(pan=-1.0, fx=-12.0, dsp=False, record_processed=False)
        st["inputs"]["headset"]["pan"] = 0.5
        st["inputs"]["line"].update(main=S.OFF_DB, **{"stream-a": -6.0})
        st["returns"]["playback"]["stream-b"] = -3.0
    yield variant("routing", mixed)


def digest(messages: list) -> str:
    return hashlib.sha256("".join(messages).encode()).hexdigest()


def golden() -> dict:
    out = {"default": None, "cases": {}}
    for name, st in cases():
        m = wire(S.writes(st))
        out["cases"][name] = {"messages": len(m), "sha256": digest(m)}
        if name == "default":
            out["default"] = m
    return out


def main():
    if len(sys.argv) > 1:
        st = dict(cases())[sys.argv[1]]
        print("\n".join(wire(S.writes(st))))
        return
    json.dump(golden(), sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
