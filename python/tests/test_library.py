"""The library against the hand-written cases (tests/golden.json) and the generated ones (tests/vectors.json)."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "python"))
import dubai_salik_parkin as dsp  # noqa: E402


def load(name):
    with open(os.path.join(ROOT, "tests", name), encoding="utf-8") as f:
        return json.load(f)


def subset(expected, got):
    """Every key the case names must match; the answer may carry more keys."""
    return all(got.get(k) == v for k, v in expected.items())


class Golden(unittest.TestCase):
    def test_cases(self):
        for c in load("golden.json")["cases"]:
            with self.subTest(case=c["id"]):
                fn, a = c["call"], c["args"]
                if fn == "salik_toll":
                    got = dsp.salik_toll(a["when"], a.get("gate"), a.get("ramadan"), a.get("holiday_or_event", False))
                elif fn == "salik_trip":
                    got = dsp.salik_trip(a["legs"], a.get("ramadan"), a.get("holiday_or_event", False))
                elif fn == "parking_fee":
                    got = dsp.parking_fee(a["zone"], a["hours"], a.get("peak", False))
                elif fn == "parking_day":
                    got = dsp.parking_day(a["zone"], a["arrive"], a["leave"], on=a.get("on"),
                                          holidays=a.get("holidays", ()), ramadan=a.get("ramadan"))
                elif fn == "commute_month":
                    got = dsp.commute_month(a["month"], a["out"], a.get("back"),
                                            days=a.get("days", ("mon", "tue", "wed", "thu", "fri")),
                                            parking=a.get("parking"), holidays=a.get("holidays", ()),
                                            leave_days=a.get("leave_days", 0), ramadan=a.get("ramadan"))
                elif fn == "gates":
                    got = {"names": [g["gate"] for g in dsp.gates(a.get("on"))]}
                elif fn == "is_ramadan":
                    got = {"value": dsp.is_ramadan(a["on"])}
                else:
                    self.fail("unknown call " + fn)
                self.assertTrue(subset(c["expect"], got), "%s: expected %s, got %s" % (c["id"], c["expect"], got))

    def test_every_case_says_why(self):
        for c in load("golden.json")["cases"]:
            self.assertTrue(c.get("why"), c["id"])


class Vectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = load("vectors.json")

    def test_made_from_this_data(self):
        self.assertEqual(self.v["data_checked"], dsp.data["checked"])

    def test_salik_toll(self):
        for c in self.v["salik_toll"]:
            self.assertEqual(dsp.salik_toll(c["when"], c["gate"], c["ramadan"], c["holiday_or_event"]), c["answer"])

    def test_salik_trip(self):
        for c in self.v["salik_trip"]:
            self.assertEqual(dsp.salik_trip(c["legs"], ramadan=c["ramadan"]), c["answer"])

    def test_parking_day(self):
        for c in self.v["parking_day"]:
            self.assertEqual(dsp.parking_day(c["zone"], c["arrive"], c["leave"], on=c["on"], holidays=c["holidays"],
                                             ramadan=c["ramadan"]), c["answer"])

    def test_commute_month(self):
        for c in self.v["commute_month"]:
            got = dsp.commute_month(c["month"], c["out"], c["back"], days=c["days"], parking=c["parking"],
                                    holidays=c["holidays"], leave_days=c["leave_days"])
            del got["lines"]
            self.assertEqual(got, c["answer"])


class Rules(unittest.TestCase):
    def test_bad_input(self):
        with self.assertRaises(ValueError):
            dsp.salik_toll("2001-01-01T08:00")
        with self.assertRaises(ValueError):
            dsp.salik_toll("2026-12-21T08:00", gate="No Such Gate")
        with self.assertRaises(ValueError):
            dsp.parking_zone("ZZ")
        with self.assertRaises(ValueError):
            dsp.parking_fee("A", 7)
        with self.assertRaises(ValueError):
            dsp.parking_day("A", "10:00", "09:00")

    def test_special_zone_points_to_its_page(self):
        z = dsp.data["parking"]["special_zones"][0]
        with self.assertRaises(ValueError) as e:
            dsp.parking_zone(z["zone"])
        self.assertIn("https://", str(e.exception))

    def test_month_adds_up(self):
        r = dsp.commute_month("2026-11", {"time": "08:00", "gates": ["Al Barsha"]},
                              {"time": "18:00", "gates": ["Al Barsha"]},
                              parking={"zone": "C", "arrive": "08:30", "leave": "12:30"})
        self.assertAlmostEqual(r["total"], r["salik"] + r["salik_vat"] + r["parking"], places=2)
        self.assertAlmostEqual(sum(l["salik"] for l in r["lines"]), r["salik"], places=2)
        self.assertAlmostEqual(sum(l["parking"] for l in r["lines"]), r["parking"], places=2)


if __name__ == "__main__":
    unittest.main()
