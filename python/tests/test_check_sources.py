"""The monthly check: it must see a changed fee, a changed day and a page it could not read. No network."""
import datetime
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location("check_sources", os.path.join(ROOT, "tools", "check_sources.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)


def zone(letters, area, hours, days, fees):
    cells = "".join('<div class="field--name-field-cell x">' + "".join('<div class="field__item">%s</div>' % c for c in row)
                    + "</div>" for row in fees)
    names = (("time-table-title", "Zone " + letters), ("time-table-sub-title", "%s (Zone Code %s)" % (area, letters)),
             ("time-slot", hours), ("day-slot", days))
    return '<div class="paragraph--type--time-table x">' + "".join(
        '<div class="field--name-field-%s x"><div class="field__item">%s</div></div>' % n for n in names) + cells + "</div>"


def page(change=None):
    """A page built from our own tables in the shape of the operator's; `change` edits one zone."""
    out = []
    fares = cs.load("parkin_tariffs.csv")
    vat = 1 + cs.load("parkin_rules.json")["vat"]["rate"]
    for z in cs.load("parkin_zones.csv"):
        if z["zone"] == "MS":
            continue
        fees = [["%g Hour" % (14 if r["hours"] == "24" else float(r["hours"])), "%.2f" % (float(r["off_peak_aed"]) * vat),
                 "%.2f" % (float(r["peak_aed"]) * vat)] for r in fares if r["zone"] == z["zone"]]
        out.append([z["zone"], z["description"], "8AM -10PM", "Monday to Saturday", fees])
    for s in cs.load("parkin_special_zones.csv"):
        if cs.PARKIN in s["sources"].split():
            hours = {"08:00-22:00": "8am to 10pm", "08:00-24:00": "8:00am to 11:59pm", "00:00-24:00": "24 Hours"}[s["hours"]]
            out.append([s["zone"], s["area"], hours, {"mon-sat": "Monday to Saturday", "every day": "Everyday"}[s["days"]],
                        [["1 Hour", "4.2", "4.2"]]])
    if change:
        change(out)
    return "<html>" + "".join(zone(*z) for z in out) + "</html>"


class ParkinPage(unittest.TestCase):
    def test_same_page_same_tables(self):
        self.assertEqual(cs.compare_parkin(page()), [])

    def test_a_new_fee_is_seen(self):
        def dearer(zones):
            zones[0][4][1][1] = "5.25"
        diff = cs.compare_parkin(page(dearer))
        self.assertEqual(len(diff), 1)
        self.assertIn("zone A", diff[0])

    def test_a_lost_free_sunday_is_seen(self):
        def every_day(zones):
            next(z for z in zones if z[0] == "Q")[3] = "Monday to Sunday"
        self.assertTrue(any("zone Q" in d for d in cs.compare_parkin(page(every_day))))

    def test_new_and_lost_letters_are_seen(self):
        def swap(zones):
            next(z for z in zones if z[0] == "V")[0] = "YZ"
        diff = " ".join(cs.compare_parkin(page(swap)))
        self.assertIn("zone YZ", diff)
        self.assertIn("zone V", diff)

    def test_a_page_without_the_table_is_an_error(self):
        for text in ("", "<html><body><div id='root'></div></body></html>", page(lambda z: z.__delitem__(slice(3, None)))):
            with self.assertRaises(ValueError):
                cs.compare_parkin(text)


class Report(unittest.TestCase):
    AGREES = {"state": "agrees", "differences": [], "url": "https://example.org/"}

    def test_quiet_when_all_is_well(self):
        self.assertEqual(cs.report(self.AGREES, [("a", "https://a", 200, "")], [("s", "https://s", "2026-12-23", False)]), "")

    def test_an_unread_page_is_said(self):
        text = cs.report({"state": "not read", "detail": "HTTP 503", "url": "https://example.org/"}, [], [])
        self.assertIn("could NOT be read", text)
        self.assertIn("HTTP 503", text)

    def test_salik_is_never_asked_and_falls_due(self):
        src = cs.load("sources.json")
        hand = cs.by_hand(src, datetime.date(2100, 1, 1))
        self.assertTrue({"salik_variable_rates", "salik_faq", "salik_news_vat_2026"} <= {h[0] for h in hand})
        self.assertTrue(all(h[3] for h in hand))
        self.assertIn("NOT read by this check", cs.report(self.AGREES, [], hand))


if __name__ == "__main__":
    unittest.main()
