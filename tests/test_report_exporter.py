"""
tests/test_report_exporter.py
Hafta 10: Gelişmiş CSV/JSON rapor dışa aktarım, arama, filtreleme ve sıralama testleri.
"""
import json
import os
import tempfile
import unittest

from src.data_loader import FinancialDataLoader
from src.sector_analysis import SectorAnalyzer
from src.anomaly_detector import FinancialAnomalyDetector
from src.ml_anomaly import HybridAnomalyEngine
from src.trend_analysis import TrendAnalyzer
from src.credit_dupont import DuPontAnalyzer, CreditRatingEngine
from src.report_exporter import ReportExporter


class TestReportExporter(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "companies_financials.csv")
        all_companies = FinancialDataLoader.load_from_csv(csv_path)
        latest_period = max(c.period for c in all_companies)
        cls.companies = [c for c in all_companies if c.period == latest_period]

        cls.analyzer = SectorAnalyzer(cls.companies)
        detector = FinancialAnomalyDetector(z_threshold=1.5)
        base_risks = {
            c.code: detector.evaluate_risk(cls.analyzer.compare_company_with_sector(c.code))
            for c in cls.companies
        }
        cls.hybrid_reports = HybridAnomalyEngine().analyze_all_companies(
            cls.companies, cls.analyzer.company_ratios, base_risks
        )
        cls.trend_reports = TrendAnalyzer(all_companies).analyze_all()
        cls.dupont_reports = DuPontAnalyzer.analyze_all(cls.companies)
        cls.credit_ratings = CreditRatingEngine.rate_all(
            cls.companies, cls.analyzer.company_ratios, cls.hybrid_reports, cls.trend_reports
        )

    def _build(self, **kwargs):
        return ReportExporter.build_summary_rows(
            companies=self.companies,
            company_ratios=self.analyzer.company_ratios,
            hybrid_reports=self.hybrid_reports,
            trend_reports=self.trend_reports,
            credit_ratings=self.credit_ratings,
            dupont_reports=self.dupont_reports,
            **kwargs,
        )

    def test_build_all_rows_and_sorting(self):
        rows = self._build(sort_by="risk", descending=True)
        self.assertEqual(len(rows), 10)
        self.assertGreaterEqual(rows[0]["hybrid_risk_score"], rows[-1]["hybrid_risk_score"])

        credit_sorted = self._build(sort_by="credit", descending=True)
        self.assertGreaterEqual(credit_sorted[0]["credit_score"], credit_sorted[-1]["credit_score"])

    def test_search_and_filters(self):
        by_query = self._build(query="ASELS")
        self.assertEqual(len(by_query), 1)
        self.assertEqual(by_query[0]["code"], "ASELS_SIM")

        by_sector = self._build(sector="Savunma ve Bilişim")
        self.assertTrue(len(by_sector) >= 3)
        self.assertTrue(all(r["sector"] == "Savunma ve Bilişim" for r in by_sector))

        by_grade = self._build(credit_grade="CCC")
        self.assertTrue(len(by_grade) >= 1)
        self.assertTrue(all(r["credit_grade"] == "CCC" for r in by_grade))

    def test_csv_and_json_export_strings(self):
        rows = self._build(sector="Savunma ve Bilişim")
        csv_text = ReportExporter.to_csv(rows, include_bom=True)
        self.assertTrue(csv_text.startswith("\ufeffKod,Şirket Adı,Sektör"))
        self.assertIn("ASELS_SIM", csv_text)

        json_text = ReportExporter.to_json(rows, metadata={"version": "0.10.0"})
        parsed = json.loads(json_text)
        self.assertEqual(parsed["meta"]["version"], "0.10.0")
        self.assertEqual(parsed["total_records"], len(rows))
        self.assertEqual(len(parsed["companies"]), len(rows))

    def test_export_files_writes_utf8_outputs(self):
        rows = self._build()
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "rapor.csv")
            json_path = os.path.join(tmpdir, "rapor.json")
            ReportExporter.export_files(rows, csv_path, json_path, metadata={"test": True})

            self.assertTrue(os.path.exists(csv_path))
            self.assertTrue(os.path.exists(json_path))
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["total_records"], 10)


if __name__ == "__main__":
    unittest.main()
