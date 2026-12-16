"""
src/credit_dupont.py
Hafta 9 (v0.9.0 - Faz 2): DuPont Kârlılık Ayrıştırması (ROE Analizi) ve
AAA–CCC Kurumsal Kredi Notu (Credit Rating) Motoru.
Harici kütüphane gerektirmeden şirketlerin özkaynak kârlılığının ana kaynağını ayrıştırır
ve çok boyutlu finansal skorlama ile uluslararası standartta kurumsal kredi notu üretir.
"""
from typing import List, Dict, Any, Optional
from src.ratios import safe_divide


def map_score_to_rating(score: float) -> Dict[str, str]:
    """0-100 arası kredi skorunu AAA–CCC harf notuna ve kurumsal sınıfa dönüştürür."""
    if score >= 85.0:
        return {
            "grade": "AAA",
            "label": "En Yüksek Yatırım Kalitesi",
            "tier": "Yatırım Yapılabilir",
            "color": "#10b981",
            "badge_class": "tag-low"
        }
    if score >= 75.0:
        return {
            "grade": "AA",
            "label": "Yüksek Yatırım Kalitesi",
            "tier": "Yatırım Yapılabilir",
            "color": "#10b981",
            "badge_class": "tag-low"
        }
    if score >= 65.0:
        return {
            "grade": "A",
            "label": "Güçlü Yatırım Yapılabilir",
            "tier": "Yatırım Yapılabilir",
            "color": "#38bdf8",
            "badge_class": "tag-low"
        }
    if score >= 52.0:
        return {
            "grade": "BBB",
            "label": "Yatırım Yapılabilir (Orta)",
            "tier": "Yatırım Yapılabilir",
            "color": "#38bdf8",
            "badge_class": "tag-med"
        }
    if score >= 40.0:
        return {
            "grade": "BB",
            "label": "Spekülatif / Yakın İzleme",
            "tier": "Yatırım Yapılabilir Altı",
            "color": "#f59e0b",
            "badge_class": "tag-med"
        }
    if score >= 26.0:
        return {
            "grade": "B",
            "label": "Yüksek Kredi Riski",
            "tier": "Yatırım Yapılabilir Altı",
            "color": "#f97316",
            "badge_class": "tag-high"
        }
    return {
        "grade": "CCC",
        "label": "Kritik Temerrüt Riski",
        "tier": "Yatırım Yapılabilir Altı",
        "color": "#ef4444",
        "badge_class": "tag-high"
    }


class DuPontAnalyzer:
    """
    3 Faktörlü DuPont Kârlılık Ayrıştırması:
    ROE = Net Kâr Marjı × Aktif Devir Hızı × Özkaynak Çarpanı
    """

    @staticmethod
    def analyze_company(company: Any) -> Dict[str, Any]:
        bs = company.balance_sheet
        inc = company.income_statement

        sales = inc.net_sales
        net_profit = inc.net_profit
        total_assets = bs.total_assets
        total_equity = bs.total_equity

        net_margin = safe_divide(net_profit, sales)
        asset_turnover = safe_divide(sales, total_assets)

        negative_equity = total_equity <= 0
        if negative_equity:
            equity_multiplier = None
            dupont_roe = None
            primary_driver = "Negatif Özkaynak / Teknik İflas Riski"
            quality_note = (
                "Özkaynak sıfır veya negatif olduğu için DuPont özkaynak çarpanı anlamsızdır; "
                "şirketin sermaye yapısının acilen güçlendirilmesi gerekmektedir."
            )
        else:
            equity_multiplier = safe_divide(total_assets, total_equity)
            if net_margin is not None and asset_turnover is not None and equity_multiplier is not None:
                dupont_roe = round(net_margin * asset_turnover * equity_multiplier, 4)
            else:
                dupont_roe = safe_divide(net_profit, total_equity)

            if net_profit < 0:
                primary_driver = "Net Zarar Kaynaklı Negatif Kârlılık"
                quality_note = (
                    "Şirket dönem zararı üretmektedir; kaldıraç çarpanı zararı özkaynaklar üzerinde büyütmektedir."
                )
            elif equity_multiplier is not None and equity_multiplier >= 3.5:
                primary_driver = "Yüksek Finansal Kaldıraç (Borç Çarpanı) Destekli"
                quality_note = (
                    f"Özkaynak çarpanı ({equity_multiplier:.2f}x) yüksektir; ROE ağırlıklı olarak borç kaldıracı "
                    "ile desteklenmektedir, faiz ve borç çevirme riski izlenmelidir."
                )
            elif net_margin is not None and net_margin >= 0.14:
                primary_driver = "Yüksek Kâr Marjı Odaklı (Kaliteli Büyüme)"
                quality_note = (
                    f"Net kâr marjı (%{net_margin * 100:.1f}) güçlüdür; özkaynak kârlılığı sağlıklı operasyonel "
                    "kâr marjından beslenmektedir."
                )
            elif asset_turnover is not None and asset_turnover >= 1.5:
                primary_driver = "Yüksek Varlık Verimliliği (Devir Hızı) Odaklı"
                quality_note = (
                    f"Aktif devir hızı ({asset_turnover:.2f}x) yüksektir; şirket varlıklarını hızlı ciroya "
                    "dönüştürerek kârlılık sağlamaktadır."
                )
            else:
                primary_driver = "Dengeli Operasyonel Kârlılık"
                quality_note = (
                    "Kâr marjı, varlık verimliliği ve finansal kaldıraç bileşenleri dengeli katkı sunmaktadır."
                )

        return {
            "code": company.code,
            "name": company.name,
            "sector": company.sector,
            "net_profit_margin": net_margin,
            "asset_turnover": asset_turnover,
            "equity_multiplier": equity_multiplier,
            "dupont_roe": dupont_roe,
            "negative_equity": negative_equity,
            "primary_driver": primary_driver,
            "quality_note": quality_note
        }

    @classmethod
    def analyze_all(cls, companies: List[Any]) -> Dict[str, Dict[str, Any]]:
        return {comp.code: cls.analyze_company(comp) for comp in companies}


class CreditRatingEngine:
    """
    Likidite, Borçluluk, Kârlılık, Altman Z-Score ve Hibrit ML Risk verilerini
    birleştirerek her şirket için AAA–CCC arası kurumsal kredi notu üretir.
    """

    @staticmethod
    def _clamp(value: float, low: float, high: float) -> float:
        return max(low, min(high, value))

    @classmethod
    def rate_company(
        cls,
        company: Any,
        ratios: Dict[str, Dict[str, Optional[float]]],
        hybrid_report: Optional[Dict[str, Any]] = None,
        trend_report: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        liq = ratios.get("liquidity", {})
        lev = ratios.get("leverage", {})
        prof = ratios.get("profitability", {})
        hybrid_report = hybrid_report or {}
        trend_report = trend_report or {}

        cur_ratio = liq.get("current_ratio") or 0.0
        acid_ratio = liq.get("acid_test_ratio") or 0.0
        fin_lev = lev.get("financial_leverage")
        fin_lev = 1.0 if fin_lev is None else fin_lev
        eq_ratio = lev.get("equity_ratio")
        eq_ratio = 0.0 if eq_ratio is None else eq_ratio
        net_margin = prof.get("net_profit_margin") or 0.0
        roa = prof.get("roa") or 0.0

        altman_z = float(trend_report.get("latest_altman", 1.8))
        trend_score = float(trend_report.get("trend_score", 50.0))
        hybrid_risk = float(hybrid_report.get("hybrid_risk_score", 30.0))

        # 1. Likidite Puanı (0 - 20)
        liq_score = (
            cls._clamp(cur_ratio / 2.2, 0.0, 1.0) * 12.0 +
            cls._clamp(acid_ratio / 1.4, 0.0, 1.0) * 8.0
        )

        # 2. Borçluluk & Özkaynak Gücü Puanı (0 - 25)
        lev_part = cls._clamp((1.05 - fin_lev) / 0.85, 0.0, 1.0) * 15.0
        eq_part = cls._clamp((eq_ratio + 0.10) / 0.70, 0.0, 1.0) * 10.0
        solvency_score = lev_part + eq_part

        # 3. Kârlılık Puanı (0 - 20)
        npm_part = cls._clamp((net_margin + 0.05) / 0.25, 0.0, 1.0) * 11.0
        roa_part = cls._clamp((roa + 0.03) / 0.18, 0.0, 1.0) * 9.0
        prof_score = npm_part + roa_part

        # 4. Altman Z-Score Güvenlik Puanı (0 - 20)
        altman_score = cls._clamp((altman_z - 0.5) / 2.8, 0.0, 1.0) * 20.0

        # 5. Hibrit ML & Anomali İstikrar Puanı (0 - 15)
        ml_score = cls._clamp((100.0 - hybrid_risk) / 100.0, 0.0, 1.0) * 15.0

        total_score = liq_score + solvency_score + prof_score + altman_score + ml_score

        # Sert güvenlik tavanları: negatif özkaynak veya negatif Altman Z kritik risk sınırı uygular
        if company.balance_sheet.total_equity <= 0 or altman_z < 0:
            total_score = min(total_score, 22.0)
        elif net_margin < 0:
            total_score = min(total_score, 48.0)

        total_score = round(cls._clamp(total_score, 0.0, 100.0), 1)
        rating = map_score_to_rating(total_score)

        if trend_score >= 75.0:
            outlook = "Pozitif"
        elif trend_score >= 45.0:
            outlook = "Durağan"
        else:
            outlook = "Negatif"

        return {
            "code": company.code,
            "name": company.name,
            "sector": company.sector,
            "grade": rating["grade"],
            "score": total_score,
            "label": rating["label"],
            "tier": rating["tier"],
            "outlook": outlook,
            "color": rating["color"],
            "badge_class": rating["badge_class"],
            "pillars": {
                "liquidity": round(liq_score, 1),
                "solvency": round(solvency_score, 1),
                "profitability": round(prof_score, 1),
                "altman_safety": round(altman_score, 1),
                "ml_stability": round(ml_score, 1)
            }
        }

    @classmethod
    def rate_all(
        cls,
        companies: List[Any],
        company_ratios: Dict[str, Dict[str, Dict[str, Optional[float]]]],
        hybrid_reports: Optional[Dict[str, Dict[str, Any]]] = None,
        trend_reports: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Dict[str, Any]]:
        hybrid_reports = hybrid_reports or {}
        trend_reports = trend_reports or {}
        return {
            comp.code: cls.rate_company(
                company=comp,
                ratios=company_ratios.get(comp.code, {}),
                hybrid_report=hybrid_reports.get(comp.code),
                trend_report=trend_reports.get(comp.code)
            )
            for comp in companies
        }
