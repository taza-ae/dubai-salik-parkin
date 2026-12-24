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
                    got = dsp.parking_fee(a["zone"], a["hours"], a.get("peak", False), a.get("on"))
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

    def test_vat_on_parking_has_a_first_day(self):
        self.assertEqual(dsp.data["parking"]["vat"]["from"], "2026-06-01")
        dates = {e["date"] for e in dsp.data["parking"]["history"] if "VAT" in e["event"]}
        self.assertEqual(dates, {"2026-06-01"})
        toll = [p["from"] for p in dsp.data["salik"]["periods"] if p["vat"]]
        self.assertEqual(toll, ["2026-06-01"])

    def test_fee_before_the_schedule_is_refused(self):
        with self.assertRaises(ValueError):
            dsp.parking_fee("A", 1, on="2025-04-03")

    def test_special_zones_say_where_and_when(self):
        zones = dsp.data["parking"]["special_zones"]
        for z in zones:
            self.assertTrue(z["area"], z["zone"])
            self.assertNotRegex(z["area"], r"master community|central districts?$|older districts|industrial area$", z["zone"])
            self.assertIn(z["free_on_sunday"], ("yes", "no", ""), z["zone"])
            self.assertEqual(z["free_on_sunday"], {"mon-sat": "yes", "every day": "no", "": ""}[z["days"]], z["area"])
            if not z["days"]:
                self.assertIn("sign decides", z["note"], z["area"])
        letters = {z["zone"] for z in zones}
        self.assertLessEqual({"GP", "Q", "P", "TR"}, letters)
        for z in zones:
            if z["zone"] in ("GP", "Q", "P"):
                self.assertTrue(z["hours"], z["area"])

    def test_sunday_answer_names_the_exceptions(self):
        """Every place that says parking is free on Sundays must also name the zones where it is not."""
        paid = {z["zone"] for z in dsp.data["parking"]["special_zones"] if z["free_on_sunday"] == "no"}
        self.assertEqual(paid, {"G", "GP", "M", "MP", "N", "V", "W"})
        for name in ("README.md", "FACTS.md", "llms.txt"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                blocks = [b for b in f.read().replace("\n  ", " ").split("\n") if "free on Sunday" in b]
            self.assertTrue(blocks, name)
            text = " ".join(blocks)
            for word in ("W", "N", "V", "M and MP", "Business Bay", "Dubai Islands"):
                self.assertRegex(text, r"\b%s\b" % word, "%s does not name %s" % (name, word))

    def test_sundays_in_the_two_areas_of_october_2026(self):
        """Warsan Industrial has a published answer; for Dubai Islands the table says that Sunday is our reading."""
        zones = {z["area"]: z for z in dsp.data["parking"]["special_zones"]}
        self.assertEqual((zones["Warsan Industrial"]["days"], zones["Warsan Industrial"]["free_on_sunday"]), ("mon-sat", "yes"))
        self.assertIn("our reading", zones["Dubai Islands"]["note"])

    def test_month_adds_up(self):
        r = dsp.commute_month("2026-11", {"time": "08:00", "gates": ["Al Barsha"]},
                              {"time": "18:00", "gates": ["Al Barsha"]},
                              parking={"zone": "C", "arrive": "08:30", "leave": "12:30"})
        self.assertAlmostEqual(r["total"], r["salik"] + r["salik_vat"] + r["parking"], places=2)
        self.assertAlmostEqual(sum(l["salik"] for l in r["lines"]), r["salik"], places=2)
        self.assertAlmostEqual(sum(l["parking"] for l in r["lines"]), r["parking"], places=2)


if __name__ == "__main__":
    unittest.main()
