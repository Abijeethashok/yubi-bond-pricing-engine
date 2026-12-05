from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bond_engine.conventions import DayCount, year_fraction
from bond_engine.demand import quantity_demanded
from bond_engine.models import Bond
from bond_engine.pricing import clean_price, dirty_price, risk_measures, yield_to_maturity
from bond_engine.schedule import accrued_interest, cash_flows, coupon_dates


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.bond = Bond(date(2023, 6, 15), date(2028, 6, 15), 0.04, 2, 100.0, DayCount.ACT_ACT_ISDA)
        self.settlement = date(2026, 12, 7)

    def test_schedule_is_strictly_increasing_and_ends_at_maturity(self):
        dates = coupon_dates(self.bond)
        self.assertEqual(dates[-1], self.bond.maturity_date)
        self.assertTrue(all(a < b for a, b in zip(dates, dates[1:])))
        self.assertEqual(len(cash_flows(self.bond)), 10)

    def test_maturity_cashflow_includes_face_and_coupon(self):
        final = cash_flows(self.bond)[-1]
        expected_coupon = self.bond.face_value * self.bond.coupon_rate * year_fraction(
            final.accrual_start, final.payment_date, self.bond.day_count
        )
        self.assertAlmostEqual(final.amount, self.bond.face_value + expected_coupon)

    def test_dirty_clean_accrued_identity(self):
        accrued = accrued_interest(self.bond, self.settlement)
        dirty = dirty_price(self.bond, self.settlement, 0.045)
        clean = clean_price(self.bond, self.settlement, 0.045)
        self.assertGreater(accrued, 0)
        self.assertAlmostEqual(dirty, clean + accrued, places=12)

    def test_yield_round_trip(self):
        original = 0.045
        price = dirty_price(self.bond, self.settlement, original)
        self.assertAlmostEqual(yield_to_maturity(self.bond, self.settlement, price), original, places=10)

    def test_price_falls_when_yield_rises(self):
        self.assertGreater(dirty_price(self.bond, self.settlement, 0.03), dirty_price(self.bond, self.settlement, 0.06))

    def test_duration_and_convexity_are_positive(self):
        macaulay, modified, convexity = risk_measures(self.bond, self.settlement, 0.045)
        self.assertGreater(macaulay, 0)
        self.assertGreater(modified, 0)
        self.assertGreater(convexity, 0)

    def test_supported_day_count_examples(self):
        a, b = date(2024, 1, 1), date(2025, 1, 1)
        self.assertAlmostEqual(year_fraction(a, b, DayCount.ACT_ACT_ISDA), 1.0)
        self.assertAlmostEqual(year_fraction(a, b, DayCount.ACT_360), 366 / 360)
        self.assertAlmostEqual(year_fraction(a, b, DayCount.ACT_365F), 366 / 365)
        self.assertAlmostEqual(
            year_fraction(date(2024, 2, 29), date(2024, 3, 31), DayCount.THIRTY_360_US),
            30 / 360,
        )

    def test_demand_elasticity_direction(self):
        q0 = quantity_demanded(100, 100, 1000, 1.5)
        q_up = quantity_demanded(101, 100, 1000, 1.5)
        self.assertAlmostEqual(q0, 1000)
        self.assertLess(q_up, q0)

    def test_rejects_invalid_settlement_and_yield(self):
        with self.assertRaises(ValueError):
            dirty_price(self.bond, date(2023, 1, 1), 0.04)
        with self.assertRaises(ValueError):
            dirty_price(self.bond, self.settlement, -2.0)


if __name__ == "__main__":
    unittest.main()
