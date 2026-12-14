import unittest

from stockadvisor import calculate_position_size, percent_change


class PositionSizeTests(unittest.TestCase):
    def test_share_count_is_limited_by_risk_and_investment_budgets(self):
        result = calculate_position_size(
            current_price=100,
            daily_volatility=0.02,
            investment_budget=1_000,
            risk_budget=41,
            volatility_multiplier=2,
        )

        self.assertEqual(result.shares, 10)
        self.assertEqual(result.estimated_cost, 1_000)
        self.assertEqual(result.estimated_risk, 40)

    def test_returns_zero_shares_when_one_share_exceeds_risk_budget(self):
        result = calculate_position_size(
            current_price=100,
            daily_volatility=0.02,
            investment_budget=1_000,
            risk_budget=3,
            volatility_multiplier=2,
        )

        self.assertEqual(result.shares, 0)

    def test_rejects_non_positive_budgets(self):
        with self.assertRaisesRegex(ValueError, "Risk budget"):
            calculate_position_size(100, 0.02, 1_000, 0)


class PriceChangeTests(unittest.TestCase):
    def test_calculates_change_from_previous_close(self):
        self.assertAlmostEqual(percent_change(95, 100), -5.0)


if __name__ == "__main__":
    unittest.main()
