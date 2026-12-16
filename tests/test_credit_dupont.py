"""
tests/test_credit_dupont.py
Hafta 9: DuPont ROE ayrıştırması ve AAA–CCC kurumsal kredi notu motoru birim testleri.
"""
import os
import unittest
from src.data_loader import FinancialDataLoader
from src.sector_analysis import SectorAnalyzer
from src.anomaly_detector import FinancialAnomalyDetector
from src.ml_anomaly import HybridAnomalyEngine
from src.trend_analysis import TrendAnalyzer
from src.credit_dupont import DuPontAnalyzer, CreditRatingEngine, map_score_to_rating


class TestCreditRatingAndDuPont(unittest.TestCase):

    def setUp(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        csv_path = os.path.join(base_dir, "data", "companies_financials.csv")
        all_comps = FinancialDataLoader.load_from_csv(csv_path)
        latest_period = max(c.period for c in all_comps)
        self.companies = [c for c in all_comps if c.period == latest_period]
        self.analyzer = SectorAnalyzer(self.companies)

        detector = FinancialAnomalyDetector(z_threshold=1.5)
        base_risks = {
            c.code: detector.evaluate_risk(self.analyzer.compare_company_with_sector(c.code))
            for c in self.companies
        }
        self.hybrid = HybridAnomalyEngine().analyze_all_companies(
            self.companies, self.analyzer.company_ratios, base_risks
        )
        self.trends = TrendAnalyzer(all_comps).analyze_all()

    def test_dupont_identity_matches_direct_roe_for_positive_equity(self):
        dupont_all = DuPontAnalyzer.analyze_all(self.companies)
        for comp in self.companies:
            rep = dupont_all[comp.code]
            if comp.balance_sheet.total_equity > 0:
                self.assertFalse(rep["negative_equity"])
                direct_roe = comp.income_statement.net_profit / comp.balance_sheet.total_equity
                self.assertAlmostEqual(rep["dupont_roe"], direct_roe, places=2)
                product = rep["net_profit_margin"] * rep["asset_turnover"] * rep["equity_multiplier"]
                self.assertAlmostEqual(rep["dupont_roe"], product, places=3)

    def test_dupont_handles_negative_equity_safely(self):
        risky = next(c for c in self.companies if c.code == "RISKY_TECH")
        rep = DuPontAnalyzer.analyze_company(risky)
        self.assertTrue(rep["negative_equity"])
        self.assertIsNone(rep["equity_multiplier"])
        self.assertIsNone(rep["dupont_roe"])
        self.assertIn("Negatif Özkaynak", rep["primary_driver"])

    def test_credit_rating_orders_strong_company_above_risky_company(self):
        ratings = CreditRatingEngine.rate_all(
            self.companies, self.analyzer.company_ratios, self.hybrid, self.trends
        )
        self.assertEqual(len(ratings), len(self.companies))
        self.assertIn(ratings["LOGOS_SIM"]["grade"], ("AAA", "AA", "A"))
        self.assertEqual(ratings["RISKY_TECH"]["grade"], "CCC")
        self.assertGreater(ratings["LOGOS_SIM"]["score"], ratings["RISKY_TECH"]["score"])

    def test_credit_rating_pillars_and_outlook(self):
        ratings = CreditRatingEngine.rate_all(
            self.companies, self.analyzer.company_ratios, self.hybrid, self.trends
        )
        asels = ratings["ASELS_SIM"]
        self.assertIn("pillars", asels)
        self.assertEqual(len(asels["pillars"]), 5)
        self.assertIn(asels["outlook"], ("Pozitif", "Durağan", "Negatif"))
        self.assertEqual(asels["tier"], "Yatırım Yapılabilir")

    def test_map_score_to_rating_scale_boundaries(self):
        self.assertEqual(map_score_to_rating(90)["grade"], "AAA")
        self.assertEqual(map_score_to_rating(78)["grade"], "AA")
        self.assertEqual(map_score_to_rating(68)["grade"], "A")
        self.assertEqual(map_score_to_rating(55)["grade"], "BBB")
        self.assertEqual(map_score_to_rating(42)["grade"], "BB")
        self.assertEqual(map_score_to_rating(30)["grade"], "B")
        self.assertEqual(map_score_to_rating(15)["grade"], "CCC")


if __name__ == "__main__":
    unittest.main()
