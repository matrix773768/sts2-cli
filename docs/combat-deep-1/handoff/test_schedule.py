import unittest
from schedule import select, replay


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.ids = [str(i) for i in range(20)]
        self.v = {i: [1] * 8 for i in self.ids}
        self.v["19"] = [3] * 8

    def run_arm(self, mode="race", p=("0",), **opts):
        return select(self.ids, p, lambda i, j: self.v[i][j], mode, **opts)

    def test_late_challenger(self):
        self.assertEqual(self.run_arm()["choice"], "19")
        self.assertEqual(self.run_arm("top")["choice"], "0")
        self.assertEqual(self.run_arm("sync")["choice"], "19")

    def test_cost(self):
        for m, n in [("race", 64), ("top", 64), ("sync", 160)]:
            a = self.run_arm(m)
            self.assertEqual(a["calls"], n)
            self.assertEqual(len(set(map(tuple, a["trace"]))), n)

    def test_never_reads_rejected_tail(self):
        del self.v["18"][2:]
        self.assertNotIn("18", self.run_arm()["finalists"])
        self.v["18"].extend([999] * 6)
        self.assertEqual(self.run_arm()["choice"], "19")
        self.assertEqual(self.run_arm("sync")["choice"], "18")

    def test_top_no_hidden_read(self):
        del self.v["19"]
        self.assertEqual(self.run_arm("top")["calls"], 64)

    def test_protection(self):
        self.v["0"] = [-1] * 8
        for m in ("top", "race"):
            self.assertIn("0", self.run_arm(m)["finalists"])
            self.assertIn("18", self.run_arm(m, p=("0", "18"))["finalists"])

    def test_final_recheck(self):
        self.v["19"] = [4, 4] + [-1] * 6
        self.assertEqual(self.run_arm()["choice"], "0")

    def test_reject_invalid(self):
        for kw in [dict(k=1), dict(keep=0), dict(p=("x",)), dict(mode="other")]:
            with self.assertRaises(ValueError):
                self.run_arm(**kw)
        self.v["0"][0] = float("nan")
        with self.assertRaises(ValueError):
            self.run_arm()

    def test_one(self):
        self.ids = ["0"]
        self.assertEqual(self.run_arm()["calls"], 8)

    def test_remainder(self):
        self.ids = self.ids[:7]
        t, r = self.run_arm("top"), self.run_arm()
        self.assertTrue(0 <= r["calls"] - t["calls"] < 8)

    def test_parent_tie(self):
        self.v["19"] = [1] * 8
        out = replay(dict(order=self.ids, protected=["17"], values=self.v))
        self.assertEqual({x["choice"] for x in out.values()}, {"17"})


if __name__ == "__main__":
    unittest.main()
