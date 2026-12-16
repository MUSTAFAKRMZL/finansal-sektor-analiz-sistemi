"""
tests/test_portfolio_comparison.py
Hafta 8: Çoklu şirket kafa kafaya kıyaslama ve ağırlıklı portföy risk analizi birim testleri.
"""
import os
import unittest
from src.data_loader import FinancialDataLoader
from src.sector_analysis import SectorAnalyzer
from src.anomaly_detector import FinancialAnomalyDetector
from src.ml_anomaly import HybridAnomalyEngine
from src.trend_analysis import TrendAnalyzer
from src.portfolio_comparison import CompanyComparator, PortfolioRiskAnalyzer, normalize_weights


class TestPortfolioComparison(unittest.TestCase):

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

    def test_compare_three_companies_identifies_strong_leader(self):
        res = CompanyComparator.compare(
            ["LOGOS_SIM", "ASELS_SIM", "RISKY_TECH"],
            self.companies,
            self.analyzer.company_ratios,
            self.hybrid,
            self.trends
        )
        self.assertEqual(len(res["compared_codes"]), 3)
        self.assertEqual(len(res["metrics"]), 9)
        self.assertNotEqual(res["overall_winner"], "RISKY_TECH")
        self.assertGreater(res["win_counts"][res["overall_winner"]], 0)

    def test_compare_rejects_invalid_count_or_unknown_code(self):
        with self.assertRaises(ValueError):
            CompanyComparator.compare(["ASELS_SIM"], self.companies, self.analyzer.company_ratios, self.hybrid)
        with self.assertRaises(ValueError):
            CompanyComparator.compare(
                ["ASELS_SIM", "OLMAYAN"], self.companies, self.analyzer.company_ratios, self.hybrid
            )

    def test_portfolio_weighted_risk_reflects_allocations(self):
        safe_port = PortfolioRiskAnalyzer.analyze(
            [{"code": "LOGOS_SIM", "weight": 60}, {"code": "ASELS_SIM", "weight": 40}],
            self.companies,
            self.analyzer.company_ratios,
            self.hybrid,
            self.trends
        )
        risky_port = PortfolioRiskAnalyzer.analyze(
            [{"code": "RISKY_TECH", "weight": 80}, {"code": "ASELS_SIM", "weight": 20}],
            self.companies,
            self.analyzer.company_ratios,
            self.hybrid,
            self.trends
        )
        self.assertLess(safe_port["weighted_hybrid_risk"], risky_port["weighted_hybrid_risk"])
        self.assertEqual(risky_port["top_risk_contributor"], "RISKY_TECH")
        self.assertAlmostEqual(sum(h["weight_pct"] for h in safe_port["holdings"]), 100.0, places=1)

    def test_portfolio_diversification_improves_across_sectors(self):
        single_sec = PortfolioRiskAnalyzer.analyze(
            [{"code": "ASELS_SIM", "weight": 50}, {"code": "LOGOS_SIM", "weight": 50}],
            self.companies,
            self.analyzer.company_ratios,
            self.hybrid,
            self.trends
        )
        multi_sec = PortfolioRiskAnalyzer.analyze(
            [
                {"code": "ASELS_SIM", "weight": 34},
                {"code": "BIMAS_SIM", "weight": 33},
                {"code": "FROTO_SIM", "weight": 33}
            ],
            self.companies,
            self.analyzer.company_ratios,
            self.hybrid,
            self.trends
        )
        self.assertGreater(multi_sec["diversification_score"], single_sec["diversification_score"])
        self.assertEqual(len(multi_sec["sector_distribution"]), 3)

    def test_normalize_weights_and_invalid_portfolio_edge_cases(self):
        norm = normalize_weights([25, 75])
        self.assertAlmostEqual(norm[0], 0.25)
        self.assertAlmostEqual(norm[1], 0.75)
        with self.assertRaises(ValueError):
            normalize_weights([0, 0])
        with self.assertRaises(ValueError):
            PortfolioRiskAnalyzer.analyze(
                [{"code": "ASELS_SIM", "weight": -10}],
                self.companies, self.analyzer.company_ratios, self.hybrid
            )


if __name__ == "__main__":
    unittest.main()
