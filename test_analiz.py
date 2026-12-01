import json, sys, unittest
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import analiz, panel

CFG = json.loads((Path(__file__).parent.parent / "config.json").read_text(encoding="utf-8"))


def seriya(n, f):
    return [(date(2023, 1, 1) + timedelta(days=i), f(i)) for i in range(n)]


class T(unittest.TestCase):
    def test_artan(self):
        g = analiz.gostericiler(seriya(800, lambda i: 100 * 1.001 ** i), kripto=True)
        self.assertAlmostEqual(g["getiri_1il"], (1.001 ** 365 - 1) * 100, places=6)
        self.assertAlmostEqual(g["en_boyuk_dusus"], 0)
        self.assertEqual(analiz.bal(g), 100)

    def test_dusen(self):
        g = analiz.gostericiler(seriya(800, lambda i: 1000 * .997 ** i), kripto=True)
        self.assertLess(analiz.bal(g), 25)

    def test_az_melumat(self):
        self.assertIsNone(analiz.gostericiler(seriya(100, lambda i: 1)))

    def test_komissiya(self):
        b = CFG["broker"]
        self.assertEqual(analiz.komissiya(90, b), 1)
        self.assertEqual(analiz.komissiya(1000, b), 2)
        self.assertEqual(analiz.komissiya(10**6, b), 100)
        self.assertEqual(analiz.budce(CFG), (90, 10))

    def test_siqnal(self):
        def k(i, cap, s1, s24):
            return {"id": i, "name": i, "symbol": i, "current_price": 1, "market_cap": cap, "total_volume": 6e8,
                    "price_change_percentage_1h_in_currency": s1, "price_change_percentage_24h_in_currency": s24}
        s = analiz.siqnallar([k("a", 2e9, 6, 8), k("kicik", 1e6, 50, 90), k("sakit", 2e9, 1, 2), k("d", 2e9, None, -12)], CFG["xeberdarliq"])
        self.assertEqual([(x["id"], x["istiqamet"]) for x in s], [("a", "yuxarı"), ("d", "aşağı")])
        self.assertEqual(len(analiz.tekrarsiz(s, {"a:yuxarı": 100000}, 100100, 12)), 1)

    def test_panel(self):
        g = analiz.gostericiler(seriya(800, lambda i: 100 + i), kripto=True)
        h = panel.qur({"ETF": [{**g, "simvol": "<x>", "bal": 5, "risk": "Orta"}]}, CFG, "indi", ["Y"])
        self.assertIn("&lt;x&gt;", h)


if __name__ == "__main__":
    unittest.main()
