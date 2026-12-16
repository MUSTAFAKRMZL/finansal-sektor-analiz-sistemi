"""
src/portfolio_comparison.py
Hafta 8 (v0.8.0 - Faz 2): Çoklu Şirket Kafa Kafaya Kıyaslama ve Yatırım Portföyü Risk Analizi.
Kullanıcının 2 veya 3 şirketi tüm temel finansal rasyoları, Altman Z-Score ve hibrit risk
skorlarıyla yan yana karşılaştırmasını ve seçili şirketlerden oluşan ağırlıklı bir yatırım
portföyünün toplam riskini, çeşitlendirme düzeyini ve sektör dağılımını hesaplamasını sağlar.
"""
from typing import List, Dict, Any, Optional


def normalize_weights(raw_weights: List[float]) -> List[float]:
    """Pozitif ağırlıkları toplamı 1.0 olacak şekilde normalize eder."""
    total = sum(raw_weights)
    if total <= 0:
        raise ValueError("Portföy ağırlıklarının toplamı sıfırdan büyük olmalıdır.")
    return [w / total for w in raw_weights]


class CompanyComparator:
    """2 veya 3 şirketi finansal oranlar ve risk göstergeleri bazında yan yana kıyaslar."""

    COMPARISON_METRICS = [
        {"key": "current_ratio", "label": "Cari Oran", "category": "liquidity", "higher_is_better": True, "format": "ratio"},
        {"key": "acid_test_ratio", "label": "Asit-Test Oranı", "category": "liquidity", "higher_is_better": True, "format": "ratio"},
        {"key": "financial_leverage", "label": "Finansal Kaldıraç", "category": "leverage", "higher_is_better": False, "format": "ratio"},
        {"key": "equity_ratio", "label": "Özkaynak Oranı", "category": "leverage", "higher_is_better": True, "format": "pct"},
        {"key": "net_profit_margin", "label": "Net Kâr Marjı", "category": "profitability", "higher_is_better": True, "format": "pct"},
        {"key": "roe", "label": "Özkaynak Kârlılığı (ROE)", "category": "profitability", "higher_is_better": True, "format": "pct"},
        {"key": "roa", "label": "Aktif Kârlılığı (ROA)", "category": "profitability", "higher_is_better": True, "format": "pct"},
        {"key": "altman_z", "label": "Altman Z-Score", "category": "trend", "higher_is_better": True, "format": "ratio"},
        {"key": "hybrid_risk_score", "label": "Hibrit Risk Puanı", "category": "risk", "higher_is_better": False, "format": "score"},
    ]

    @classmethod
    def compare(
        cls,
        company_codes: List[str],
        companies: List[Any],
        company_ratios: Dict[str, Dict[str, Dict[str, Optional[float]]]],
        hybrid_reports: Dict[str, Dict[str, Any]],
        trend_reports: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """2 veya 3 şirketi yan yana kıyaslar ve her metrik için kazanan şirketi belirler."""
        unique_codes: List[str] = []
        for code in company_codes:
            c = str(code).strip().upper()
            if c and c not in unique_codes:
                unique_codes.append(c)

        if len(unique_codes) < 2 or len(unique_codes) > 3:
            raise ValueError("Kafa kafaya kıyaslama için en az 2, en fazla 3 farklı şirket seçilmelidir.")

        comp_map = {c.code: c for c in companies}
        missing = [c for c in unique_codes if c not in comp_map]
        if missing:
            raise ValueError(f"Bulunamayan şirket kodu: {', '.join(missing)}")

        trend_reports = trend_reports or {}
        selected_companies = []
        win_counts = {c: 0 for c in unique_codes}

        for code in unique_codes:
            comp = comp_map[code]
            h_rep = hybrid_reports.get(code, {})
            t_rep = trend_reports.get(code, {})
            selected_companies.append({
                "code": comp.code,
                "name": comp.name,
                "sector": comp.sector,
                "period": comp.period,
                "hybrid_risk_score": round(float(h_rep.get("hybrid_risk_score", 0.0)), 1),
                "hybrid_risk_level": h_rep.get("hybrid_risk_level", "Bilinmiyor"),
                "altman_z": round(float(t_rep.get("latest_altman", 0.0)), 2)
            })

        metric_rows = []
        for m in cls.COMPARISON_METRICS:
            values: Dict[str, Optional[float]] = {}
            for code in unique_codes:
                cat = m["category"]
                if cat == "risk":
                    val = float(hybrid_reports.get(code, {}).get("hybrid_risk_score", 0.0))
                elif cat == "trend":
                    val = trend_reports.get(code, {}).get("latest_altman")
                    val = float(val) if val is not None else None
                else:
                    val = company_ratios.get(code, {}).get(cat, {}).get(m["key"])
                values[code] = round(val, 4) if val is not None else None

            valid_pairs = [(c, v) for c, v in values.items() if v is not None]
            best_code = None
            if valid_pairs:
                if m["higher_is_better"]:
                    best_code = max(valid_pairs, key=lambda item: item[1])[0]
                else:
                    best_code = min(valid_pairs, key=lambda item: item[1])[0]
                win_counts[best_code] += 1

            metric_rows.append({
                "key": m["key"],
                "label": m["label"],
                "format": m["format"],
                "higher_is_better": m["higher_is_better"],
                "values": values,
                "best_code": best_code
            })

        overall_winner = max(
            unique_codes,
            key=lambda c: (win_counts[c], -float(hybrid_reports.get(c, {}).get("hybrid_risk_score", 0.0)))
        )

        return {
            "compared_codes": unique_codes,
            "companies": selected_companies,
            "metrics": metric_rows,
            "win_counts": win_counts,
            "overall_winner": overall_winner,
            "overall_winner_name": comp_map[overall_winner].name
        }


class PortfolioRiskAnalyzer:
    """Seçilen şirketlerden oluşan ağırlıklı yatırım portföyünün toplam riskini ve sağlığını hesaplar."""

    @classmethod
    def analyze(
        cls,
        allocations: List[Dict[str, Any]],
        companies: List[Any],
        company_ratios: Dict[str, Dict[str, Dict[str, Optional[float]]]],
        hybrid_reports: Dict[str, Dict[str, Any]],
        trend_reports: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Portföy tahsis listesinden ([{"code": "ASELS_SIM", "weight": 50}, ...])
        ağırlıklı risk puanı, beklenen finansal sağlık, sektör dağılımı ve çeşitlendirme skorunu üretir.
        """
        if not allocations:
            raise ValueError("Portföy analizi için en az bir şirket ve ağırlık girilmelidir.")

        comp_map = {c.code: c for c in companies}
        trend_reports = trend_reports or {}

        # Aynı şirket birden fazla girildiyse ağırlıklarını birleştir
        merged: Dict[str, float] = {}
        for item in allocations:
            code = str(item.get("code", "")).strip().upper()
            try:
                weight = float(item.get("weight", 0))
            except (TypeError, ValueError):
                raise ValueError(f"Geçersiz ağırlık değeri: {item.get('weight')}")
            if not code or code not in comp_map:
                raise ValueError(f"Portföyde bilinmeyen şirket kodu: {code or '(boş)'}")
            if weight < 0:
                raise ValueError(f"Portföy ağırlığı negatif olamaz: {code}")
            if weight == 0:
                continue
            merged[code] = merged.get(code, 0.0) + weight

        if not merged:
            raise ValueError("Portföy ağırlıklarının toplamı sıfırdan büyük olmalıdır.")

        codes = list(merged.keys())
        norm_weights = normalize_weights([merged[c] for c in codes])

        weighted_risk = 0.0
        weighted_altman = 0.0
        weighted_current = 0.0
        weighted_leverage = 0.0
        weighted_margin = 0.0
        weighted_roe = 0.0
        sector_weights: Dict[str, float] = {}
        holdings = []

        for code, w in zip(codes, norm_weights):
            comp = comp_map[code]
            ratios = company_ratios.get(code, {})
            h_rep = hybrid_reports.get(code, {})
            t_rep = trend_reports.get(code, {})

            risk_score = float(h_rep.get("hybrid_risk_score", 0.0))
            altman_z = float(t_rep.get("latest_altman", 0.0))
            cur_r = float(ratios.get("liquidity", {}).get("current_ratio") or 0.0)
            lev_r = float(ratios.get("leverage", {}).get("financial_leverage") or 0.0)
            npm_r = float(ratios.get("profitability", {}).get("net_profit_margin") or 0.0)
            roe_r = float(ratios.get("profitability", {}).get("roe") or 0.0)

            risk_contrib = risk_score * w
            weighted_risk += risk_contrib
            weighted_altman += altman_z * w
            weighted_current += cur_r * w
            weighted_leverage += lev_r * w
            weighted_margin += npm_r * w
            weighted_roe += roe_r * w

            sector_weights[comp.sector] = sector_weights.get(comp.sector, 0.0) + w

            holdings.append({
                "code": code,
                "name": comp.name,
                "sector": comp.sector,
                "weight_pct": round(w * 100.0, 1),
                "hybrid_risk_score": round(risk_score, 1),
                "risk_contribution": round(risk_contrib, 2),
                "altman_z": round(altman_z, 2)
            })

        # Herfindahl-Hirschman İndeksi (HHI) ile çeşitlendirme skoru (0-100)
        hhi_companies = sum(w * w for w in norm_weights)
        hhi_sectors = sum(sw * sw for sw in sector_weights.values())
        # Tek şirkette HHI=1.0 -> 0 puan; çoklu şirket ve farklı sektörlerde yüksek puan
        diversification_score = round(
            max(0.0, min(100.0, ((1.0 - hhi_companies) * 60.0 + (1.0 - hhi_sectors) * 40.0) * 1.45)),
            1
        )

        weighted_risk = round(weighted_risk, 1)
        if weighted_risk >= 55.0:
            risk_level = "Yüksek Riskli Portföy"
            badge_class = "tag-high"
        elif weighted_risk >= 28.0:
            risk_level = "Orta Riskli / Dengeli Portföy"
            badge_class = "tag-med"
        else:
            risk_level = "Düşük Riskli / Güvenli Portföy"
            badge_class = "tag-low"

        # Risk katkısına göre sıralı en büyük risk kaynağı
        top_risk_holding = max(holdings, key=lambda h: h["risk_contribution"])
        sector_dist_pct = {sec: round(sw * 100.0, 1) for sec, sw in sector_weights.items()}

        advice_parts = []
        if weighted_risk >= 55.0:
            advice_parts.append(
                f"Portföy riski yüksek ({weighted_risk}/100); en yüksek risk katkısı {top_risk_holding['code']} "
                f"(%{top_risk_holding['weight_pct']} ağırlık) şirketinden gelmektedir."
            )
        elif weighted_risk >= 28.0:
            advice_parts.append(
                f"Portföy dengeli-orta risk seviyesindedir ({weighted_risk}/100); "
                f"{top_risk_holding['code']} pozisyonu yakından izlenmelidir."
            )
        else:
            advice_parts.append(
                f"Portföy düşük riskli ve güçlü bilanço yapısına sahiptir ({weighted_risk}/100, "
                f"Ort. Altman Z: {weighted_altman:.2f})."
            )

        if len(sector_weights) == 1:
            only_sec = next(iter(sector_weights.keys()))
            advice_parts.append(
                f"Tüm yatırım tek sektörde ({only_sec}) yoğunlaşmıştır; farklı sektör ekleyerek çeşitlendirme artırılabilir."
            )
        else:
            advice_parts.append(
                f"Portföy {len(sector_weights)} farklı sektöre yayılmıştır (Çeşitlendirme Puanı: {diversification_score}/100)."
            )

        return {
            "holding_count": len(holdings),
            "holdings": holdings,
            "weighted_hybrid_risk": weighted_risk,
            "portfolio_risk_level": risk_level,
            "badge_class": badge_class,
            "weighted_altman_z": round(weighted_altman, 2),
            "weighted_current_ratio": round(weighted_current, 2),
            "weighted_leverage": round(weighted_leverage, 2),
            "weighted_net_margin": round(weighted_margin, 4),
            "weighted_roe": round(weighted_roe, 4),
            "diversification_score": diversification_score,
            "sector_distribution": sector_dist_pct,
            "top_risk_contributor": top_risk_holding["code"],
            "advice": " ".join(advice_parts)
        }
