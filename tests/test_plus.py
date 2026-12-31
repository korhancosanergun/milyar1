import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib.util import find_spec


@unittest.skipUnless(
    find_spec("numpy") and find_spec("gmpy2"), "optional arithmetic dependencies"
)
class PlusTests(unittest.TestCase):
    def test_digits(self):
        from milyar1.plus import centered12, residue12, mpz

        for m in [3, 4, 11]:
            for x in [0, 1, 4095, 4096, 2 ** (12 * m - 2)]:
                self.assertEqual(residue12(centered12(mpz(x), m)), x)

    def test_bad_save(self):
        from milyar1.plus import read_save

        with TemporaryDirectory() as d:
            p = Path(d) / "sample"
            for size in [0, 700, 701]:
                p.write_bytes(bytes(size))
                with self.assertRaises(ValueError):
                    read_save(p)

    def test_relation(self):
        from milyar1.plus import advance

        self.assertEqual(
            advance(3, 19, lambda x, w: (pow(x, 2**w, 101), 0), 101, 4),
            pow(3, 2**19, 101),
        )
        with self.assertRaises(ArithmeticError):
            advance(3, 4, lambda x, w: (pow(x, 2**w, 101) + 1, 0), 101, 4)
