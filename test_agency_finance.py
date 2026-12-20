import unittest
from agency_finance import cash_forecast, margin_bridge, revision_cost

class MarginTests(unittest.TestCase):
    def test_two_extra_rounds(self):
        # Illustrative: 20,000 fee, 8,000 planned margin, 4,200 of extra work.
        b = margin_bridge(20000, 12000, {"extra revision rounds": 4200})
        self.assertEqual(b.planned_margin, 8000)
        self.assertEqual(b.actual_margin, 3800)
        self.assertEqual(b.actual_margin_pct, 19.0)
        self.assertEqual(b.fee_needed_for_planned_margin_pct, 27000.0)
        self.assertEqual(b.largest_leak, "extra revision rounds")

    def test_no_extras_keeps_margin(self):
        b = margin_bridge(10000, 6000)
        self.assertEqual(b.margin_lost, 0)
        self.assertIsNone(b.largest_leak)

    def test_target_margin(self):
        b = margin_bridge(20000, 12000, {"scope creep": 3000}, target_margin_pct=30)
        self.assertAlmostEqual(b.fee_needed_for_target_margin_pct, 21428.57, places=2)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            margin_bridge(0, 100)
        with self.assertRaises(ValueError):
            margin_bridge(100, -1)

    def test_revision_cost(self):
        self.assertEqual(revision_cost(2, 15, 140), 4200)

class CashTests(unittest.TestCase):
    def test_thirteen_weeks(self):
        f = cash_forecast(10000, [5000]*13, [6000]*13)
        self.assertEqual(len(f.weeks), 13)
        self.assertEqual(f.lowest_cash, -3000)
        self.assertEqual(f.lowest_week, 13)
        self.assertIn(13, f.weeks_below_floor)

    def test_downside_is_worse(self):
        f = cash_forecast(50000, [10000]*13, [9000]*13, floor=20000)
        self.assertLess(f.downside_lowest_cash, f.lowest_cash)

    def test_mismatched_weeks(self):
        with self.assertRaises(ValueError):
            cash_forecast(0, [1, 2], [1])

if __name__ == "__main__":
    unittest.main()
