"""What the io44 is sent, without an io44: every case of tests/cases.py against tests/golden.json.
    python3 -m unittest discover -s tests -t ."""
import json
import os
import unittest

from tests import cases as C

HERE = os.path.dirname(os.path.abspath(__file__))


class Messages(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(HERE, "golden.json")) as f:
            self.golden = json.load(f)
        self.now = C.golden()

    def test_the_same_cases(self):
        self.assertEqual(sorted(self.now["cases"]), sorted(self.golden["cases"]))

    def test_the_default_message_by_message(self):
        for i, (got, want) in enumerate(zip(self.now["default"], self.golden["default"])):
            self.assertEqual(got, want, f"default case, message {i}")
        self.assertEqual(len(self.now["default"]), len(self.golden["default"]))

    def test_every_case(self):
        for name, want in self.golden["cases"].items():
            with self.subTest(case=name):
                self.assertEqual(self.now["cases"].get(name), want)

    def test_no_message_has_a_nan_or_infinity(self):
        # the device code refuses them (device._set); none of the cases may make one
        import struct
        from io44 import settings as S
        from io44.device import FLOAT_KINDS
        for name, st in C.cases():
            for w in S.writes(st):
                if w[0] == "mprm":
                    continue
                data = w[3]
                for (u,) in struct.iter_unpack("<I", data[:len(data) // 4 * 4]):
                    if w[2] in FLOAT_KINDS and (u >> 23) & 0xFF == 0xFF:
                        self.fail(f"{name}: {w[2]} has a NaN or infinity")


if __name__ == "__main__":
    unittest.main()
