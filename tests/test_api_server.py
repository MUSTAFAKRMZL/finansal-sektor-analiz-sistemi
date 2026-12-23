"""
tests/test_api_server.py
Hafta 5: REST API Sunucusu, SQLite dinamik veri geri yükleme ve canlı simülasyon uç noktası testleri.
"""
import os
import json
import threading
import unittest
import urllib.request
import urllib.error

from src.data_loader import FinancialDataLoader
from src.database import DatabaseManager
from src.api_server import create_api_server


class TestAPIServer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.test_db = "test_api_server.db"
        if os.path.exists(cls.test_db):
            os.remove(cls.test_db)

        db = DatabaseManager(cls.test_db)
        csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "companies_financials.csv")
        companies = FinancialDataLoader.load_from_csv(csv_path)
        for comp in companies:
            db.save_company(comp)

        cls.server = create_api_server(
            host="127.0.0.1",
            port=0,
            db_path=cls.test_db,
            static_dir=os.path.dirname(os.path.dirname(__file__))
        )
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        if os.path.exists(cls.test_db):
            os.remove(cls.test_db)

    def _get_json(self, path):
        with urllib.request.urlopen(f"{self.base_url}{path}") as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_health_endpoint(self):
        status, data = self._get_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["version"], "0.10.0")
        self.assertEqual(data["total_companies"], 10)
        self.assertEqual(data["total_period_records"], 30)
        self.assertEqual(data["latest_period"], "2025/12")

    def test_companies_and_detail_endpoints(self):
        status, data = self._get_json("/api/companies")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["companies"]), 10)

        status_detail, detail = self._get_json("/api/companies/ASELS_SIM")
        self.assertEqual(status_detail, 200)
        self.assertEqual(detail["company"]["code"], "ASELS_SIM")
        self.assertIn("ratios", detail)
        self.assertIn("commentary", detail)
        self.assertIn("trend_report", detail)

        # Olmayan şirket 404 dönmeli
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(f"{self.base_url}/api/companies/OLMAYAN_SIRKET")
        self.assertEqual(ctx.exception.code, 404)

    def test_sectors_endpoint(self):
        status, data = self._get_json("/api/sectors")
        self.assertEqual(status, 200)
        self.assertIn("Savunma ve Bilişim", data["sectors"])

    def test_clusters_endpoint(self):
        status, data = self._get_json("/api/clusters")
        self.assertEqual(status, 200)
        self.assertEqual(data["k"], 3)
        self.assertEqual(len(data["points"]), 10)

    def test_post_analyze_simulation(self):
        payload = {
            "name": "API Test Teknoloji A.Ş.",
            "sector": "Savunma ve Bilişim",
            "current_assets": 25000000,
            "inventories": 5000000,
            "cash": 8000000,
            "total_assets": 50000000,
            "short_term_debt": 10000000,
            "total_debt": 20000000,
            "equity": 30000000,
            "net_sales": 60000000,
            "net_profit": 9000000
        }
        req = urllib.request.Request(
            f"{self.base_url}/api/analyze",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            res_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(res_data["name"], "API Test Teknoloji A.Ş.")
            self.assertAlmostEqual(res_data["ratios"]["liquidity"]["current_ratio"], 2.5, places=2)
            self.assertIn("altman", res_data)
            self.assertIn("commentary", res_data)

    def test_security_blocks_python_and_db_files(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(f"{self.base_url}/src/models.py")
        self.assertEqual(ctx.exception.code, 403)

    def test_upload_csv_and_delete_company_crud(self):
        csv_content = (
            "code,name,sector,period,cash_and_equivalents,accounts_receivable,inventories,"
            "other_current_assets,tangible_assets,intangible_assets,other_non_current_assets,"
            "short_term_financial_debt,short_term_trade_payables,other_short_term_debt,"
            "long_term_financial_debt,other_long_term_debt,paid_in_capital,retained_earnings,"
            "net_period_profit_bs,net_sales,cost_of_sales,operating_expenses,financial_expenses,"
            "tax_expenses,net_profit\n"
            "UPLOAD_CO,Yuklenen Test A.S.,Savunma ve Bilişim,2025/12,5000000,8000000,2000000,"
            "1000000,10000000,4000000,1000000,3000000,4000000,1000000,5000000,1000000,"
            "8000000,5000000,4000000,30000000,18000000,5000000,1000000,1000000,4000000\n"
        )
        req = urllib.request.Request(
            f"{self.base_url}/api/upload",
            data=json.dumps({"format": "csv", "content": csv_content}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 201)
            res = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(res["uploaded_records"], 1)
            self.assertIn("UPLOAD_CO", res["company_codes"])
            self.assertEqual(res["total_companies"], 11)

        # Yüklenen şirketi sil
        del_req = urllib.request.Request(f"{self.base_url}/api/companies/UPLOAD_CO", method="DELETE")
        with urllib.request.urlopen(del_req) as del_resp:
            self.assertEqual(del_resp.status, 200)
            del_data = json.loads(del_resp.read().decode("utf-8"))
            self.assertEqual(del_data["status"], "deleted")
            self.assertEqual(del_data["total_companies"], 10)

        # Tekrar silinmeye çalışıldığında 404 dönmeli
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(urllib.request.Request(f"{self.base_url}/api/companies/UPLOAD_CO", method="DELETE"))
        self.assertEqual(ctx.exception.code, 404)

    def test_create_company_via_post_and_cleanup(self):
        payload = {
            "code": "NEW_CRUD",
            "name": "Yeni CRUD Teknoloji A.Ş.",
            "sector": "Savunma ve Bilişim",
            "current_assets": 20000000,
            "inventories": 3000000,
            "cash": 6000000,
            "total_assets": 45000000,
            "short_term_debt": 10000000,
            "total_debt": 18000000,
            "equity": 27000000,
            "net_sales": 55000000,
            "net_profit": 8000000
        }
        req = urllib.request.Request(
            f"{self.base_url}/api/companies",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 201)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["code"], "NEW_CRUD")

        # Temizlik
        urllib.request.urlopen(urllib.request.Request(f"{self.base_url}/api/companies/NEW_CRUD", method="DELETE"))

    def test_compare_and_portfolio_endpoints(self):
        cmp_req = urllib.request.Request(
            f"{self.base_url}/api/compare",
            data=json.dumps({"codes": ["LOGOS_SIM", "ASELS_SIM", "RISKY_TECH"]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(cmp_req) as resp:
            self.assertEqual(resp.status, 200)
            cmp_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(cmp_data["compared_codes"]), 3)
            self.assertIn("overall_winner", cmp_data)

        port_req = urllib.request.Request(
            f"{self.base_url}/api/portfolio",
            data=json.dumps({
                "allocations": [
                    {"code": "ASELS_SIM", "weight": 40},
                    {"code": "BIMAS_SIM", "weight": 35},
                    {"code": "FROTO_SIM", "weight": 25}
                ]
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(port_req) as resp:
            self.assertEqual(resp.status, 200)
            port_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(port_data["holding_count"], 3)
            self.assertIn("weighted_hybrid_risk", port_data)
            self.assertEqual(len(port_data["sector_distribution"]), 3)

    def test_credit_ratings_endpoint(self):
        status, data = self._get_json("/api/credit-ratings")
        self.assertEqual(status, 200)
        self.assertEqual(data["total_companies"], 10)
        self.assertEqual(len(data["ratings"]), 10)
        self.assertIn("dupont", data)
        # En yüksek puanlı şirket en başta gelmeli
        self.assertGreaterEqual(data["ratings"][0]["score"], data["ratings"][-1]["score"])
        self.assertEqual(data["ratings"][-1]["code"], "RISKY_TECH")
        self.assertEqual(data["ratings"][-1]["grade"], "CCC")

    def test_companies_filter_and_export_endpoints(self):
        status, data = self._get_json("/api/companies?q=ASELS&sort=risk&order=desc")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["companies"][0]["code"], "ASELS_SIM")

        # CSV dışa aktarım
        with urllib.request.urlopen(f"{self.base_url}/api/export?format=csv&q=ASELS") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("text/csv", resp.headers.get("Content-Type", ""))
            csv_body = resp.read().decode("utf-8")
            self.assertIn("ASELS_SIM", csv_body)

        # JSON dışa aktarım
        with urllib.request.urlopen(f"{self.base_url}/api/export?format=json&grade=CCC") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("application/json", resp.headers.get("Content-Type", ""))
            parsed = json.loads(resp.read().decode("utf-8"))
            self.assertGreaterEqual(parsed["total_records"], 1)
            self.assertTrue(all(r["credit_grade"] == "CCC" for r in parsed["companies"]))

        # Geçersiz format 400 dönmeli
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(f"{self.base_url}/api/export?format=xml")
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
