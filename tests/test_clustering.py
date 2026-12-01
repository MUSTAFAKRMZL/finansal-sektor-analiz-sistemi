"""
tests/test_clustering.py
Hafta 7: K-Means kümeleme ve 2D şirket benzerlik haritası birim testleri.
"""
import os
import unittest
from src.data_loader import FinancialDataLoader
from src.sector_analysis import SectorAnalyzer
from src.anomaly_detector import FinancialAnomalyDetector
from src.ml_anomaly import HybridAnomalyEngine
from src.clustering import KMeansClusterer


class TestKMeansClustering(unittest.TestCase):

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

    def test_kmeans_assigns_all_companies_to_three_clusters(self):
        result = KMeansClusterer(n_clusters=3).fit_predict(
            self.companies, self.analyzer.company_ratios, self.hybrid
        )
        self.assertEqual(result["k"], 3)
        self.assertEqual(len(result["clusters"]), 3)
        self.assertEqual(len(result["points"]), len(self.companies))
        for pt in result["points"]:
            self.assertGreaterEqual(pt["x"], 0.0)
            self.assertLessEqual(pt["x"], 100.0)
            self.assertGreaterEqual(pt["y"], 0.0)
            self.assertLessEqual(pt["y"], 100.0)

    def test_risky_company_lands_in_highest_risk_cluster(self):
        result = KMeansClusterer(n_clusters=3).fit_predict(
            self.companies, self.analyzer.company_ratios, self.hybrid
        )
        risky_pt = next(p for p in result["points"] if p["code"] == "RISKY_TECH")
        strong_pt = next(p for p in result["points"] if p["code"] == "LOGOS_SIM")
        self.assertEqual(risky_pt["cluster_id"], 2)
        self.assertEqual(strong_pt["cluster_id"], 0)

    def test_small_company_count_edge_case(self):
        one_comp = self.companies[:1]
        result = KMeansClusterer(n_clusters=3).fit_predict(
            one_comp, self.analyzer.company_ratios, self.hybrid
        )
        self.assertEqual(result["k"], 1)
        self.assertEqual(len(result["points"]), 1)

    def test_empty_companies_returns_safe_empty_result(self):
        result = KMeansClusterer(n_clusters=3).fit_predict([], {}, {})
        self.assertEqual(result["k"], 0)
        self.assertEqual(result["clusters"], [])
        self.assertEqual(result["points"], [])


if __name__ == "__main__":
    unittest.main()
