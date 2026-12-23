"""
src/report_exporter.py
Hafta 10 (v0.10.0): Gelişmiş CSV/JSON analiz raporu dışa aktarım ve filtreleme motoru.
Sıfır dış bağımlılıkla (yalnızca Python standart kütüphanesi) çalışır.
"""
import csv
import io
import json
from typing import Any, Dict, List, Optional


class ReportExporter:
    """Şirket finansal analiz sonuçlarını filtreleyen, sıralayan ve CSV/JSON olarak dışa aktaran sınıf."""

    CSV_COLUMNS = [
        ("code", "Kod"),
        ("name", "Şirket Adı"),
        ("sector", "Sektör"),
        ("period", "Dönem"),
        ("current_ratio", "Cari Oran"),
        ("financial_leverage", "Finansal Kaldıraç"),
        ("net_profit_margin", "Net Kâr Marjı (%)"),
        ("roe", "ROE (%)"),
        ("altman_z", "Altman Z-Score"),
        ("credit_grade", "Kredi Notu"),
        ("credit_score", "Kredi Puanı"),
        ("dupont_driver", "DuPont Ana Sürücü"),
        ("trend_score", "Trend Sağlık Puanı"),
        ("hybrid_risk_score", "Hibrit Risk Puanı"),
        ("hybrid_risk_level", "Risk Seviyesi"),
    ]

    SORT_FIELDS = {
        "risk": "hybrid_risk_score",
        "credit": "credit_score",
        "altman": "altman_z",
        "trend": "trend_score",
        "roe": "roe",
        "name": "name",
        "code": "code",
    }

    @staticmethod
    def _safe_round(value: Optional[float], digits: int = 2) -> Optional[float]:
        if value is None:
            return None
        try:
            return round(float(value), digits)
        except (TypeError, ValueError):
            return None

    @classmethod
    def build_summary_rows(
        cls,
        companies: List[Any],
        company_ratios: Dict[str, Any],
        hybrid_reports: Dict[str, Any],
        trend_reports: Dict[str, Any],
        credit_ratings: Dict[str, Any],
        dupont_reports: Optional[Dict[str, Any]] = None,
        query: Optional[str] = None,
        sector: Optional[str] = None,
        credit_grade: Optional[str] = None,
        risk_level: Optional[str] = None,
        max_risk: Optional[float] = None,
        sort_by: Optional[str] = None,
        descending: bool = False,
    ) -> List[Dict[str, Any]]:
        """Analiz verilerini birleştirir, arama/filtre koşullarını ve sıralamayı uygular."""
        dupont_reports = dupont_reports or {}
        q_norm = (query or "").strip().lower()
        sector_norm = (sector or "").strip().lower()
        grade_norm = (credit_grade or "").strip().upper()
        risk_norm = (risk_level or "").strip().lower()

        rows: List[Dict[str, Any]] = []
        for comp in companies:
            code = comp.code
            ratios = company_ratios.get(code, {})
            h_rep = hybrid_reports.get(code, {})
            t_rep = trend_reports.get(code, {})
            c_rat = credit_ratings.get(code, {})
            d_rep = dupont_reports.get(code, {})

            liq = ratios.get("liquidity", {})
            lev = ratios.get("leverage", {})
            prof = ratios.get("profitability", {})

            npm = prof.get("net_profit_margin")
            roe = prof.get("roe")

            row = {
                "code": code,
                "name": comp.name,
                "sector": comp.sector,
                "period": comp.period,
                "current_ratio": cls._safe_round(liq.get("current_ratio"), 2),
                "financial_leverage": cls._safe_round(lev.get("financial_leverage"), 2),
                "net_profit_margin": cls._safe_round(npm * 100, 2) if npm is not None else None,
                "roe": cls._safe_round(roe * 100, 2) if roe is not None else None,
                "altman_z": cls._safe_round(t_rep.get("latest_altman"), 2),
                "credit_grade": c_rat.get("grade"),
                "credit_score": cls._safe_round(c_rat.get("score"), 1),
                "dupont_driver": d_rep.get("dominant_driver"),
                "trend_score": cls._safe_round(t_rep.get("trend_score"), 1),
                "hybrid_risk_score": cls._safe_round(h_rep.get("hybrid_risk_score", 0.0), 1),
                "hybrid_risk_level": h_rep.get("hybrid_risk_level", "Bilinmiyor"),
            }

            if q_norm:
                haystack = f"{row['code']} {row['name']} {row['sector']} {row['credit_grade'] or ''}".lower()
                if q_norm not in haystack:
                    continue

            if sector_norm and sector_norm != "all" and row["sector"].lower() != sector_norm:
                continue

            if grade_norm and grade_norm != "ALL" and (row["credit_grade"] or "").upper() != grade_norm:
                continue

            if risk_norm and risk_norm != "all" and risk_norm not in (row["hybrid_risk_level"] or "").lower():
                continue

            if max_risk is not None and (row["hybrid_risk_score"] or 0.0) > max_risk:
                continue

            rows.append(row)

        if sort_by and sort_by in cls.SORT_FIELDS:
            field = cls.SORT_FIELDS[sort_by]
            if field in ("name", "code"):
                rows.sort(key=lambda r: str(r.get(field) or "").lower(), reverse=descending)
            else:
                rows.sort(
                    key=lambda r: (r.get(field) is None, r.get(field) if r.get(field) is not None else 0.0),
                    reverse=descending,
                )

        return rows

    @classmethod
    def to_csv(cls, rows: List[Dict[str, Any]], include_bom: bool = True) -> str:
        """Analiz satırlarını Excel uyumlu UTF-8 CSV metnine dönüştürür."""
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow([label for _, label in cls.CSV_COLUMNS])
        for row in rows:
            writer.writerow(["" if row.get(key) is None else row.get(key) for key, _ in cls.CSV_COLUMNS])
        content = output.getvalue()
        return f"\ufeff{content}" if include_bom else content

    @classmethod
    def to_json(cls, rows: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None) -> str:
        """Analiz satırlarını ve üst verileri yapılandırılmış JSON metnine dönüştürür."""
        payload = {
            "meta": metadata or {},
            "total_records": len(rows),
            "companies": rows,
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @classmethod
    def export_files(
        cls,
        rows: List[Dict[str, Any]],
        csv_path: str,
        json_path: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """CSV ve JSON rapor dosyalarını diske kaydeder."""
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            f.write(cls.to_csv(rows, include_bom=True))
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(cls.to_json(rows, metadata=metadata))
        return {"csv_path": csv_path, "json_path": json_path}
