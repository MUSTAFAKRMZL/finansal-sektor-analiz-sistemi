"""
src/clustering.py
Hafta 7 (v0.7.0): K-Means Kümeleme Algoritması ve 2D Şirket Benzerlik Haritası.
Harici makine öğrenmesi kütüphanesi gerektirmeden saf Python ile şirketleri
finansal dayanıklılık ve kârlılık profillerine göre otomatik kümelere ayırır.
"""
import math
from typing import List, Dict, Any, Optional


def _distance(p1: List[float], p2: List[float]) -> float:
    """İki vektör arasındaki Öklid mesafesini hesaplar."""
    total = sum((a - b) ** 2 for a, b in zip(p1, p2))
    return math.sqrt(total)


class KMeansClusterer:
    """Şirketleri finansal benzerliklerine göre K-Means algoritmasıyla gruplayan sınıf."""

    CLUSTER_PROFILES = [
        {"name": "Güçlü & Sağlam Profil", "color": "#10b981", "badge_class": "tag-low"},
        {"name": "Dengeli / Operasyonel Profil", "color": "#38bdf8", "badge_class": "tag-med"},
        {"name": "Yüksek Riskli / Baskı Altında", "color": "#ef4444", "badge_class": "tag-high"},
    ]

    def __init__(self, n_clusters: int = 3, max_iter: int = 50):
        self.n_clusters = max(1, n_clusters)
        self.max_iter = max_iter

    @staticmethod
    def _clamp(value: float, low: float, high: float) -> float:
        return max(low, min(high, value))

    @classmethod
    def compute_2d_coordinates(cls, ratios: Dict[str, Dict[str, Optional[float]]]) -> Dict[str, float]:
        """
        Şirketin rasyolarından 2D harita koordinatları (0-100) üretir:
        - X Ekseni: Finansal Dayanıklılık (Cari Oran + Özkaynak Oranı)
        - Y Ekseni: Kârlılık ve Verimlilik (Net Kâr Marjı + ROA)
        """
        liq = ratios.get("liquidity", {})
        lev = ratios.get("leverage", {})
        prof = ratios.get("profitability", {})

        cur_ratio = liq.get("current_ratio") or 0.0
        eq_ratio = lev.get("equity_ratio")
        if eq_ratio is None:
            eq_ratio = 0.0
        net_margin = prof.get("net_profit_margin") or 0.0
        roa = prof.get("roa") or 0.0

        # X: Finansal Dayanıklılık (0 - 100)
        cr_score = cls._clamp(cur_ratio / 3.2, 0.0, 1.0) * 50.0
        eq_score = cls._clamp((eq_ratio + 0.30) / 1.05, 0.0, 1.0) * 50.0
        x = round(cls._clamp(cr_score + eq_score, 2.0, 98.0), 1)

        # Y: Kârlılık & Verimlilik (0 - 100)
        npm_score = cls._clamp((net_margin + 0.25) / 0.50, 0.0, 1.0) * 55.0
        roa_score = cls._clamp((roa + 0.15) / 0.35, 0.0, 1.0) * 45.0
        y = round(cls._clamp(npm_score + roa_score, 2.0, 98.0), 1)

        return {"x": x, "y": y}

    def fit_predict(
        self,
        companies: List[Any],
        company_ratios: Dict[str, Dict[str, Dict[str, Optional[float]]]],
        hybrid_reports: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Şirketleri K-Means ile kümelere ayırır ve 2D benzerlik haritası verisini döndürür."""
        k_eff = min(self.n_clusters, len(companies))
        if k_eff == 0:
            return {
                "k": 0,
                "inertia": 0.0,
                "x_label": "Finansal Dayanıklılık (Likidite & Özkaynak)",
                "y_label": "Kârlılık & Verimlilik İndeksi",
                "clusters": [],
                "points": []
            }

        # 1. Her şirket için 2D koordinat vektörlerini çıkar
        raw_points = []
        for comp in companies:
            ratios = company_ratios.get(comp.code, {})
            coords = self.compute_2d_coordinates(ratios)
            risk_score = 0.0
            if hybrid_reports and comp.code in hybrid_reports:
                risk_score = float(hybrid_reports[comp.code].get("hybrid_risk_score", 0.0))
            raw_points.append({
                "code": comp.code,
                "name": comp.name,
                "sector": comp.sector,
                "x": coords["x"],
                "y": coords["y"],
                "vec": [coords["x"] / 100.0, coords["y"] / 100.0],
                "hybrid_risk_score": risk_score
            })

        # 2. Deterministik başlangıç merkezleri (en güçlüden en zayıfa eşit aralıklı seçim)
        sorted_indices = sorted(
            range(len(raw_points)),
            key=lambda i: raw_points[i]["x"] + raw_points[i]["y"],
            reverse=True
        )
        centroids: List[List[float]] = []
        if k_eff == 1:
            centroids.append(list(raw_points[sorted_indices[0]]["vec"]))
        else:
            for j in range(k_eff):
                pos = round(j * (len(sorted_indices) - 1) / (k_eff - 1))
                centroids.append(list(raw_points[sorted_indices[pos]]["vec"]))

        # 3. K-Means yinelemeli atama ve merkez güncelleme döngüsü
        assignments = [0] * len(raw_points)
        for _ in range(self.max_iter):
            changed = False
            for idx, pt in enumerate(raw_points):
                best_c = min(range(k_eff), key=lambda c: _distance(pt["vec"], centroids[c]))
                if assignments[idx] != best_c:
                    assignments[idx] = best_c
                    changed = True

            # Yeni küme merkezlerini hesapla
            for c in range(k_eff):
                members = [raw_points[i]["vec"] for i in range(len(raw_points)) if assignments[i] == c]
                if members:
                    centroids[c] = [
                        sum(v[0] for v in members) / len(members),
                        sum(v[1] for v in members) / len(members)
                    ]

            if not changed:
                break

        # 4. Kümeleri ortalama sağlık skoruna (centroid_x + centroid_y) göre yüksekten düşüğe sırala
        cluster_order = sorted(
            range(k_eff),
            key=lambda c: centroids[c][0] + centroids[c][1],
            reverse=True
        )
        old_to_new = {old_c: new_id for new_id, old_c in enumerate(cluster_order)}

        # Profil eşleştirme
        if k_eff == 2:
            profiles = [self.CLUSTER_PROFILES[0], self.CLUSTER_PROFILES[2]]
        elif k_eff == 1:
            profiles = [self.CLUSTER_PROFILES[1]]
        else:
            profiles = self.CLUSTER_PROFILES[:k_eff]

        inertia = 0.0
        clusters_summary = []
        for new_id in range(k_eff):
            old_c = cluster_order[new_id]
            prof = profiles[new_id]
            member_pts = [raw_points[i] for i in range(len(raw_points)) if assignments[i] == old_c]
            cx = round(centroids[old_c][0] * 100.0, 1)
            cy = round(centroids[old_c][1] * 100.0, 1)

            for m in member_pts:
                d = _distance(m["vec"], centroids[old_c])
                inertia += d * d

            avg_risk = round(
                sum(m["hybrid_risk_score"] for m in member_pts) / len(member_pts), 1
            ) if member_pts else 0.0

            clusters_summary.append({
                "id": new_id,
                "name": prof["name"],
                "color": prof["color"],
                "badge_class": prof["badge_class"],
                "centroid_x": cx,
                "centroid_y": cy,
                "count": len(member_pts),
                "avg_risk": avg_risk,
                "members": [m["code"] for m in member_pts]
            })

        points_out = []
        for idx, pt in enumerate(raw_points):
            new_id = old_to_new[assignments[idx]]
            prof = profiles[new_id]
            points_out.append({
                "code": pt["code"],
                "name": pt["name"],
                "sector": pt["sector"],
                "x": pt["x"],
                "y": pt["y"],
                "cluster_id": new_id,
                "cluster_name": prof["name"],
                "color": prof["color"],
                "hybrid_risk_score": pt["hybrid_risk_score"]
            })

        return {
            "k": k_eff,
            "inertia": round(inertia, 4),
            "x_label": "Finansal Dayanıklılık (Likidite & Özkaynak)",
            "y_label": "Kârlılık & Verimlilik İndeksi",
            "clusters": clusters_summary,
            "points": points_out
        }
