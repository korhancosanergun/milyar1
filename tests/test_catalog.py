import unittest, sys, io, contextlib
from unittest.mock import patch
from milyar1 import catalog
from milyar1.cli import main
from milyar1.gpu import vectors


def call(*args):
    out = io.StringIO()
    with (
        patch.object(sys, "argv", ["milyar1", *args]),
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(out),
    ):
        main()
    return out.getvalue()


class TestCatalog(unittest.TestCase):
    def test_interval(self):
        ks = catalog()
        self.assertEqual(ks[:3], (99901, 99831, 99819))
        for p in (2, 3, 5, 7, 11, 101, 65537):
            self.assertTrue(all((pow(10, 999999999, p) + k) % p for k in ks))

    def test_shards(self):
        ranks = []
        for i in range(1, 8):
            ranks.extend(
                int(r.split(",")[0])
                for r in call(
                    "list", "--limit", "2702", "--shard", f"{i}/7"
                ).splitlines()[1:]
            )
        self.assertEqual(sorted(ranks), list(range(1, 2703)))

    def test_bounds(self):
        for args in [
            ("show", "0"),
            ("show", "2703"),
            ("list", "--shard", "0/3"),
            ("factor", "1", "1"),
        ]:
            with self.assertRaises(SystemExit) as ex:
                call(*args)
            self.assertEqual(ex.exception.code, 2)

    def test_factor(self):
        with patch("milyar1.cli.catalog", return_value=(99999,)):
            self.assertIn("Verified", call("factor", "1", "17"))
        with self.assertRaises(SystemExit) as ex:
            call("factor", "1", "17")
        self.assertEqual(ex.exception.code, 1)

    def test_gpu_identities_all_offsets(self):
        def decode(t):
            return t[0] + 1000 * t[1] + t[2] * sum(1000**i for i in range(2, 16))

        for k in catalog():
            n = 10**48 + k
            x, r = map(decode, vectors(k))
            self.assertEqual(x, n // 3)
            self.assertEqual(x * x % n, r % n)
