"""
tests/test_performance.py
Hafta 10: Uçtan uca analiz motoru ve CSV/JSON dışa aktarım performans testleri.
"""
import os
import time
import unittest

from src.data_loader import FinancialDataLoader
from src.sector_analysis import SectorAnalyzer
from src.anomaly_detector import FinancialAnomalyDetector
from src.ml_anomaly import HybridAnomalyEngine
from src.clustering import KMeansClusterer
from src.trend_analysis import TrendAnalyzer
from src.credit_dupont import DuPontAnalyzer, CreditRatingEngine
from src.report_exporter import ReportExporter


class TestPerformance(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "companies_financials.csv")
        cls.all_companies = FinancialDataLoader.load_from_csv(csv_path)
        latest_period = max(c.period for c in cls.all_companies)
        cls.latest_companies = [c for c in cls.all_companies if c.period == latest_period]

    def test_full_analytics_pipeline_under_budget(self):
        start = time.perf_counter()

        analyzer = SectorAnalyzer(self.latest_companies)
        detector = FinancialAnomalyDetector(z_threshold=1.5)
        base_risks = {
            c.code: detector.evaluate_risk(analyzer.compare_company_with_sector(c.code))
            for c in self.latest_companies
        }
        hybrid = HybridAnomalyEngine().analyze_all_companies(
            self.latest_companies, analyzer.company_ratios, base_risks
        )
        KMeansClusterer(n_clusters=3).fit_predict(
            self.latest_companies, analyzer.company_ratios, hybrid
        )
        trends = TrendAnalyzer(self.all_companies).analyze_all()
        dupont = DuPontAnalyzer.analyze_all(self.latest_companies)
        ratings = CreditRatingEngine.rate_all(
            self.latest_companies, analyzer.company_ratios, hybrid, trends
        )
        rows = ReportExporter.build_summary_rows(
            self.latest_companies, analyzer.company_ratios, hybrid, trends, ratings, dupont
        )
        _ = ReportExporter.to_csv(rows)
        _ = ReportExporter.to_json(rows)

        elapsed = time.perf_counter() - start
        self.assertEqual(len(rows), 10)
        self.assertLess(elapsed, 2.0, f"Analiz pipeline süresi bütçeyi aştı: {elapsed:.3f}s")

    def test_export_filtering_repeated_queries_fast(self):
        analyzer = SectorAnalyzer(self.latest_companies)
        detector = FinancialAnomalyDetector(z_threshold=1.5)
        base_risks = {
            c.code: detector.evaluate_risk(analyzer.compare_company_with_sector(c.code))
            for c in self.latest_companies
        }
        hybrid = HybridAnomalyEngine().analyze_all_companies(
            self.latest_companies, analyzer.company_ratios, base_risks
        )
        trends = TrendAnalyzer(self.all_companies).analyze_all()
        ratings = CreditRatingEngine.rate_all(
            self.latest_companies, analyzer.company_ratios, hybrid, trends
        )

        start = time.perf_counter()
        for _ in range(100):
            rows = ReportExporter.build_summary_rows(
                self.latest_companies,
                analyzer.company_ratios,
                hybrid,
                trends,
                ratings,
                query="SIM",
                sort_by="risk",
                descending=True,
            )
            _ = ReportExporter.to_csv(rows)
        elapsed = time.perf_counter() - start

        self.assertLess(elapsed, 1.0, f"100 tekrarlı filtreleme + CSV ihracı çok yavaş: {elapsed:.3f}s")


if __name__ == "__main__":
    unittest.main()
