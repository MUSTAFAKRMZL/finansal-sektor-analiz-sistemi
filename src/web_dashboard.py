"""
src/web_dashboard.py
Hafta 4: İnteraktif Görsel Analiz Ekranı (Web Dashboard) Üreticisi ve Yerel Web Sunucusu.
Şirketlerin finansal rasyolarını, sektör ortalaması/medyanı karşılaştırmalarını,
Isolation Forest + Z-Score hibrit risk puanlarını, 3 yıllık tarihsel trend ve Altman Z-Score
iflas tahmin modelini, Akıllı Finansal Yorum Asistanı ve tek tıkla yazdırılabilir/PDF
finansal karnesini içeren bağımsız HTML5/JS/SVG görsel analiz ekranı üretir.
"""
import os
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from typing import List, Dict, Any, Optional
from src.models import Company

class DashboardGenerator:
    """Analiz sonuçlarını interaktif bir Web Dashboard (HTML5 + SVG Radar & Bar Grafikleri) olarak dışa aktarır."""

    @staticmethod
    def export_dashboard(
        companies: List[Company],
        sector_benchmarks: Dict[str, Any],
        company_comparisons: Dict[str, Dict[str, Any]],
        hybrid_reports: Dict[str, Dict[str, Any]],
        trend_reports: Optional[Dict[str, Any]] = None,
        commentaries: Optional[Dict[str, Any]] = None,
        cluster_report: Optional[Dict[str, Any]] = None,
        dupont_reports: Optional[Dict[str, Any]] = None,
        credit_ratings: Optional[Dict[str, Any]] = None,
        output_path: str = "dashboard.html"
    ) -> str:
        payload = {
            "companies": [
                {
                    "code": c.code,
                    "name": c.name,
                    "sector": c.sector,
                    "period": c.period,
                    "total_assets": c.balance_sheet.total_assets,
                    "total_liabilities": c.balance_sheet.total_liabilities,
                    "total_equity": c.balance_sheet.total_equity,
                    "net_sales": c.income_statement.net_sales,
                    "net_profit": c.income_statement.net_profit
                }
                for c in companies
            ],
            "sector_benchmarks": sector_benchmarks,
            "comparisons": company_comparisons,
            "hybrid_reports": hybrid_reports,
            "cluster_report": cluster_report or {},
            "trend_reports": trend_reports or {},
            "commentaries": commentaries or {},
            "dupont_reports": dupont_reports or {},
            "credit_ratings": credit_ratings or {}
        }

        json_payload = json.dumps(payload, ensure_ascii=False)

        html_content = f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Akıllı Finansal Performans ve Sektörel Anomali Analiz Sistemi</title>
    <style>
        :root {{
            --bg-dark: #0f172a;
            --bg-card: #1e293b;
            --bg-card-hover: #263449;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent-blue: #38bdf8;
            --accent-indigo: #6366f1;
            --accent-green: #10b981;
            --accent-amber: #f59e0b;
            --accent-red: #ef4444;
            --border-color: #334155;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }}
        body {{ background-color: var(--bg-dark); color: var(--text-main); line-height: 1.5; padding-bottom: 50px; }}
        header {{
            background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
            border-bottom: 1px solid var(--border-color);
            padding: 20px 32px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 16px;
        }}
        .brand h1 {{ font-size: 1.35rem; font-weight: 700; color: var(--accent-blue); letter-spacing: 0.3px; }}
        .brand p {{ font-size: 0.85rem; color: var(--text-muted); }}
        .header-actions {{ display: flex; gap: 12px; align-items: center; }}
        .badge-version {{
            background: rgba(56, 189, 248, 0.15);
            color: var(--accent-blue);
            border: 1px solid rgba(56, 189, 248, 0.4);
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
        }}
        .btn-print {{
            background: rgba(99, 102, 241, 0.2);
            color: #a5b4fc;
            border: 1px solid rgba(99, 102, 241, 0.4);
            padding: 6px 14px;
            border-radius: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }}
        .btn-print:hover {{
            background: var(--accent-indigo);
            color: #ffffff;
        }}
        .container {{ max-width: 1400px; margin: 24px auto; padding: 0 24px; }}
        .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
        .kpi-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 18px 20px;
        }}
        .kpi-title {{ font-size: 0.8rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.6px; }}
        .kpi-value {{ font-size: 1.8rem; font-weight: 700; margin-top: 6px; }}
        .kpi-sub {{ font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; }}

        .controls-bar {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 16px 20px;
            margin-bottom: 24px;
            display: flex;
            gap: 20px;
            align-items: center;
            flex-wrap: wrap;
        }}
        .control-group {{ display: flex; flex-direction: column; gap: 6px; flex: 1; min-width: 220px; }}
        .control-group label {{ font-size: 0.8rem; color: var(--text-muted); font-weight: 600; }}
        select, input {{
            background: #0f172a;
            color: var(--text-main);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 10px 12px;
            font-size: 0.92rem;
            outline: none;
        }}
        select:focus, input:focus {{ border-color: var(--accent-blue); }}

        .dashboard-grid {{ display: grid; grid-template-columns: 1.05fr 1.35fr; gap: 20px; margin-bottom: 24px; }}
        @media (max-width: 1024px) {{ .dashboard-grid {{ grid-template-columns: 1fr; }} }}
        .card {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 24px;
        }}
        .card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 12px;
            margin-bottom: 16px;
        }}
        .card-title {{ font-size: 1.02rem; font-weight: 600; color: #e2e8f0; }}

        .score-box {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 12px;
            margin-bottom: 16px;
        }}
        .score-pill {{
            background: #0f172a;
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 12px;
            text-align: center;
        }}
        .score-pill .lbl {{ font-size: 0.75rem; color: var(--text-muted); }}
        .score-pill .val {{ font-size: 1.35rem; font-weight: 700; margin-top: 4px; }}

        .alert-list {{ margin-top: 12px; display: flex; flex-direction: column; gap: 8px; max-height: 220px; overflow-y: auto; }}
        .alert-item {{
            padding: 10px 12px;
            border-radius: 8px;
            font-size: 0.84rem;
            border-left: 4px solid;
        }}
        .alert-critical {{ background: rgba(239, 68, 68, 0.12); border-left-color: var(--accent-red); color: #fecaca; }}
        .alert-warning {{ background: rgba(245, 158, 11, 0.12); border-left-color: var(--accent-amber); color: #fde68a; }}
        .alert-ok {{ background: rgba(16, 185, 129, 0.12); border-left-color: var(--accent-green); color: #a7f3d0; }}

        table {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
        th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border-color); }}
        th {{ color: var(--text-muted); font-weight: 600; background: rgba(15, 23, 42, 0.5); }}
        tr:hover {{ background: var(--bg-card-hover); }}
        .tag {{ padding: 3px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 600; display: inline-block; }}
        .tag-low {{ background: rgba(16, 185, 129, 0.2); color: #34d399; }}
        .tag-med {{ background: rgba(245, 158, 11, 0.2); color: #fbbf24; }}
        .tag-high {{ background: rgba(239, 68, 68, 0.2); color: #f87171; }}

        .commentary-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }}
        @media (max-width: 900px) {{ .commentary-grid {{ grid-template-columns: 1fr; }} }}
        .commentary-box {{
            background: #0f172a;
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 16px;
        }}
        .commentary-box h4 {{
            font-size: 0.88rem;
            color: var(--accent-blue);
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        .commentary-box ul {{ list-style-type: none; display: flex; flex-direction: column; gap: 8px; font-size: 0.84rem; }}
        .commentary-box li {{ line-height: 1.45; }}
        .commentary-box li.str {{ color: #a7f3d0; }}
        .commentary-box li.str::before {{ content: "✓ "; font-weight: bold; color: var(--accent-green); }}
        .commentary-box li.weak {{ color: #fecaca; }}
        .commentary-box li.weak::before {{ content: "⚠ "; font-weight: bold; color: var(--accent-red); }}
        .commentary-box li.rec {{ color: #e2e8f0; }}
        .commentary-box li.rec::before {{ content: "➤ "; font-weight: bold; color: var(--accent-indigo); }}

        .sim-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 16px; }}
        .btn-primary {{
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-indigo));
            color: #fff;
            border: none;
            padding: 11px 22px;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            font-size: 0.92rem;
        }}
        .btn-primary:hover {{ opacity: 0.92; }}
        .legend {{ display: flex; gap: 16px; justify-content: center; margin-top: 8px; font-size: 0.8rem; color: var(--text-muted); }}
        .legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
        .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}

        /* Print Styles for PDF / Print Output */
        @media print {{
            body {{ background-color: #ffffff; color: #000000; padding: 0; }}
            header {{ background: #f8fafc; border-bottom: 2px solid #334155; color: #000000; padding: 12px 16px; }}
            .brand h1 {{ color: #0f172a; font-size: 1.2rem; }}
            .brand p {{ color: #475569; }}
            .btn-print, .controls-bar, .sim-grid, .btn-primary, #simResultBox {{ display: none !important; }}
            .card {{ background: #ffffff; border: 1px solid #cbd5e1; color: #000000; margin-bottom: 16px; break-inside: avoid; }}
            .card-title {{ color: #0f172a; }}
            .score-pill {{ background: #f1f5f9; border-color: #cbd5e1; }}
            .score-pill .lbl {{ color: #475569; }}
            .score-pill .val {{ color: #0f172a !important; }}
            .commentary-box {{ background: #f8fafc; border-color: #e2e8f0; color: #0f172a; }}
            .commentary-box h4 {{ color: #1e293b; }}
            .commentary-box li.str {{ color: #065f46; }}
            .commentary-box li.weak {{ color: #991b1b; }}
            .commentary-box li.rec {{ color: #1e1b4b; }}
            th {{ background: #f1f5f9; color: #1e293b; border-bottom: 2px solid #94a3b8; }}
            td {{ border-bottom: 1px solid #e2e8f0; color: #1e293b; }}
            table tr:hover {{ background: transparent; }}
        }}
    </style>
</head>
<body>

<header>
    <div class="brand">
        <h1>Şirketlerin Finansal Performansını Sektörleriyle Karşılaştıran Akıllı Analiz Sistemi</h1>
        <p>Yazılım Geliştirme I • Hafta 9 (Faz 2): DuPont ROE Ayrıştırması, AAA–CCC Kredi Notu, Portföy & REST API</p>
    </div>
    <div class="header-actions">
        <button class="btn-print" onclick="window.print()">🖨️ Şirket Finansal Karnesini Yazdır / PDF</button>
        <div id="apiStatusBadge" class="badge-version">🟡 Çevrimdışı Statik Mod • Sürüm v0.9.0</div>
    </div>
</header>

<div class="container">
    <!-- Üst KPI Kartları -->
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-title">Analiz Edilen Şirket</div>
            <div class="kpi-value" id="kpiTotalCompanies">0</div>
            <div class="kpi-sub">SQLite Veritabanında Kayıtlı</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Aktif Sektör Sayısı</div>
            <div class="kpi-value" id="kpiTotalSectors">0</div>
            <div class="kpi-sub">Dinamik Benchmark Hesaplamalı</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Ortalama Hibrit Risk</div>
            <div class="kpi-value" id="kpiAvgRisk">0.0</div>
            <div class="kpi-sub">0 - 100 Ölçeğinde (Z-Skor + ML)</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Yüksek Riskli / Anomalili Şirket</div>
            <div class="kpi-value" id="kpiCriticalCount" style="color: var(--accent-red);">0</div>
            <div class="kpi-sub">Isolation Forest & Kural Tespiti</div>
        </div>
    </div>

    <!-- Filtre ve Şirket Seçim Çubuğu -->
    <div class="controls-bar">
        <div class="control-group">
            <label for="sectorSelect">Sektör Filtresi</label>
            <select id="sectorSelect" onchange="onSectorFilterChange()">
                <option value="ALL">Tüm Sektörler</option>
            </select>
        </div>
        <div class="control-group">
            <label for="companySelect">İncelenen Şirket</label>
            <select id="companySelect" onchange="renderSelectedCompany()"></select>
        </div>
    </div>

    <!-- Orta Görsel Analiz Paneli: Sol Risk & Radar, Sağ Sektör Kıyaslama Bar Grafiği -->
    <div class="dashboard-grid">
        <div class="card">
            <div class="card-header">
                <span class="card-title" id="selectedCompanyTitle">Şirket Risk & ML Anomali Profili</span>
                <span id="selectedRiskBadge" class="tag tag-low">Düşük Risk</span>
            </div>

            <div class="score-box">
                <div class="score-pill">
                    <div class="lbl">Bileşik Hibrit Risk Puanı</div>
                    <div class="val" id="valHybridScore" style="color: var(--accent-blue);">0.0 / 100</div>
                </div>
                <div class="score-pill">
                    <div class="lbl">Isolation Forest (ML) Skoru</div>
                    <div class="val" id="valIfScore" style="color: var(--accent-indigo);">0.0 / 100</div>
                </div>
                <div class="score-pill">
                    <div class="lbl">İstatistiksel & Kural Skoru</div>
                    <div class="val" id="valStatScore">0.0 / 100</div>
                </div>
                <div class="score-pill">
                    <div class="lbl">k-NN Komşuluk Sapması</div>
                    <div class="val" id="valKnnScore">0.0 / 100</div>
                </div>
            </div>

            <!-- SVG Radar Chart -->
            <div style="text-align: center; margin: 12px 0;">
                <svg id="radarSvg" width="340" height="270" viewBox="0 0 340 270"></svg>
                <div class="legend">
                    <span><i class="dot" style="background: #38bdf8;"></i> Seçili Şirket</span>
                    <span><i class="dot" style="background: #f59e0b;"></i> Sektör Ortalaması</span>
                </div>
            </div>

            <div class="card-header" style="margin-top: 12px; padding-bottom: 8px;">
                <span class="card-title" style="font-size: 0.9rem;">Tespit Edilen Anomaliler ve Finansal Uyarılar</span>
            </div>
            <div class="alert-list" id="anomalyAlertList"></div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-title">Sektör Ortalaması ve Medyanı ile Rasyo Karşılaştırması</span>
                <span style="font-size: 0.8rem; color: var(--text-muted);" id="sectorNameLabel"></span>
            </div>

            <!-- SVG Bar Chart -->
            <div style="margin-bottom: 18px; overflow-x: auto;">
                <svg id="barSvg" width="680" height="240" viewBox="0 0 680 240"></svg>
            </div>

            <!-- Detaylı Rasyo Tablosu -->
            <div style="max-height: 330px; overflow-y: auto;">
                <table>
                    <thead>
                        <tr>
                            <th>Kategori</th>
                            <th>Finansal Gösterge</th>
                            <th>Şirket</th>
                            <th>Sektör Ort.</th>
                            <th>Sektör Medyan</th>
                            <th>Fark (%)</th>
                            <th>Z-Skor</th>
                        </tr>
                    </thead>
                    <tbody id="ratioTableBody"></tbody>
                </table>
            </div>
        </div>
    </div>

    <!-- Hafta 4 Yeni: Akıllı Finansal Yorum Asistanı & Yönetici Özeti -->
    <div class="card">
        <div class="card-header">
            <div>
                <span class="card-title">🤖 Akıllı Finansal Yorum Asistanı & Yönetici Özeti</span>
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 4px;" id="commentarySubTitle">Şirketin rasyoları, makine öğrenmesi skoru ve trendine göre üretilmiş yapay zekâ analiz raporu</p>
            </div>
            <span id="commentaryRiskBadge" class="tag tag-low">Karne Hazır</span>
        </div>

        <div style="background: #0f172a; border: 1px solid var(--border-color); border-radius: 10px; padding: 16px; margin-bottom: 16px;">
            <h4 style="font-size: 0.88rem; color: var(--accent-blue); margin-bottom: 6px;">📌 Genel Yönetici Teşhisi:</h4>
            <p id="commentaryBrief" style="font-size: 0.92rem; color: #f1f5f9; line-height: 1.6;"></p>
        </div>

        <div class="commentary-grid">
            <div class="commentary-box">
                <h4>🟢 Güçlü Yönler (Strengths)</h4>
                <ul id="commentaryStrengths"></ul>
            </div>
            <div class="commentary-box">
                <h4>🔴 Zayıf Yönler ve Risk Sinyalleri (Weaknesses)</h4>
                <ul id="commentaryWeaknesses"></ul>
            </div>
            <div class="commentary-box">
                <h4>📊 Sektörel Akran Kıyaslaması (Benchmarking)</h4>
                <p id="commentaryPeer" style="font-size: 0.85rem; color: #cbd5e1; line-height: 1.55;"></p>
            </div>
            <div class="commentary-box">
                <h4>🎯 Stratejik Eylem ve İyileştirme Önerileri (CFO Advice)</h4>
                <ul id="commentaryRecs"></ul>
            </div>
        </div>
    </div>

    <!-- Hafta 9 Yeni: DuPont Kârlılık Ayrıştırması (ROE) ve Kurumsal Kredi Notu (AAA–CCC) -->
    <div class="card" style="margin-bottom: 24px;">
        <div class="card-header">
            <div>
                <span class="card-title">🏅 Kurumsal Kredi Notu (AAA–CCC) ve DuPont Kârlılık Ayrıştırması (ROE)</span>
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 4px;">ROE = Net Kâr Marjı × Aktif Devir Hızı × Özkaynak Çarpanı • 5 Boyutlu Kurumsal Kredi Skorlaması</p>
            </div>
            <span id="creditRatingBadge" class="tag tag-low">Kredi Notu: -</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; margin-bottom: 14px;">
            <div class="score-pill">
                <div class="lbl">Kurumsal Kredi Notu</div>
                <div class="val" id="valCreditGrade" style="font-size: 1.5rem; color: var(--accent-green);">-</div>
                <div style="font-size: 0.75rem; color: var(--text-muted);" id="valCreditScoreSub">Skor: 0 / 100</div>
            </div>
            <div class="score-pill">
                <div class="lbl">Yatırım Sınıfı & Görünüm</div>
                <div class="val" id="valCreditTier" style="font-size: 0.98rem; color: var(--accent-blue);">-</div>
                <div style="font-size: 0.75rem; color: var(--text-muted);" id="valCreditOutlook">Görünüm: -</div>
            </div>
            <div class="score-pill">
                <div class="lbl">1) Net Kâr Marjı</div>
                <div class="val" id="valDupontMargin" style="color: var(--accent-green);">%0.0</div>
            </div>
            <div class="score-pill">
                <div class="lbl">2) Aktif Devir Hızı</div>
                <div class="val" id="valDupontTurnover" style="color: var(--accent-blue);">0.00x</div>
            </div>
            <div class="score-pill">
                <div class="lbl">3) Özkaynak Çarpanı</div>
                <div class="val" id="valDupontMultiplier" style="color: var(--accent-amber);">0.00x</div>
            </div>
            <div class="score-pill">
                <div class="lbl">DuPont ROE Sonucu</div>
                <div class="val" id="valDupontRoe" style="color: var(--accent-indigo);">%0.0</div>
            </div>
        </div>
        <div id="dupontDriverBox" style="background: rgba(99,102,241,0.1); border: 1px solid rgba(99,102,241,0.3); border-radius: 10px; padding: 12px 16px; font-size: 0.88rem; color: #e2e8f0;"></div>
    </div>

    <!-- Hafta 4 Yeni: 3 Yıllık Tarihsel Trend Analizi ve Altman Z-Score İflas Modeli -->
    <div class="card">
        <div class="card-header">
            <div>
                <span class="card-title">📈 3 Yıllık Tarihsel Trend ve Altman Z-Score İflas Modeli (2023 - 2025)</span>
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 4px;" id="trendSubTitle">Dönemler arası büyüme oranları, rasyo değişimleri ve iflas olasılığı gidişatı</p>
            </div>
            <span id="trendTrajectoryBadge" class="tag tag-low">Gidişat: Pozitif</span>
        </div>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 16px;">
            <div class="score-pill">
                <div class="lbl">3 Yıllık Ciro Büyümesi (CAGR)</div>
                <div class="val" id="valTrendCagrSales" style="color: var(--accent-green);">%0.0</div>
            </div>
            <div class="score-pill">
                <div class="lbl">Finansal Sağlık Trend Skoru</div>
                <div class="val" id="valTrendScore" style="color: var(--accent-blue);">0 / 100</div>
            </div>
            <div class="score-pill">
                <div class="lbl">Son Dönem Altman Z-Score</div>
                <div class="val" id="valAltmanZ" style="color: var(--accent-amber);">0.00</div>
            </div>
            <div class="score-pill">
                <div class="lbl">Altman İflas Riski Sınıfı</div>
                <div class="val" id="valAltmanZone" style="font-size: 1.05rem;">-</div>
            </div>
        </div>

        <div style="overflow-x: auto;">
            <table>
                <thead>
                    <tr>
                        <th>Dönem</th>
                        <th>Net Satışlar (TL)</th>
                        <th>Net Dönem Kârı (TL)</th>
                        <th>Cari Oran</th>
                        <th>Kaldıraç Oranı</th>
                        <th>Net Kâr Marjı</th>
                        <th>Altman Z-Score</th>
                        <th>İflas Güvenlik Durumu</th>
                    </tr>
                </thead>
                <tbody id="trendPeriodsTableBody"></tbody>
            </table>
        </div>
    </div>

    <!-- Hafta 7 Yeni: K-Means Kümeleme ve 2D Şirket Benzerlik Haritası -->
    <div class="card">
        <div class="card-header">
            <div>
                <span class="card-title">🗺️ K-Means Kümeleme ve 2D Şirket Benzerlik Haritası (Scatter Plot)</span>
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 4px;">Şirketlerin finansal dayanıklılık ve kârlılık profillerine göre otomatik gruplanması (Noktalara tıklayarak şirketi seçebilirsiniz)</p>
            </div>
            <span id="clusterSummaryBadge" class="tag tag-low">K-Means (k=3)</span>
        </div>
        <div class="dashboard-grid" style="margin-bottom: 0;">
            <div style="overflow-x: auto; text-align: center;">
                <svg id="clusterSvg" width="560" height="330" viewBox="0 0 560 330"></svg>
            </div>
            <div id="clusterCardsContainer" style="display: flex; flex-direction: column; gap: 12px;"></div>
        </div>
    </div>

    <!-- Hafta 8 Yeni: Çoklu Şirket Kafa Kafaya Kıyaslama & Yatırım Portföyü Risk Analizi -->
    <div class="card" style="margin-top: 24px;">
        <div class="card-header">
            <div>
                <span class="card-title">⚖️ Çoklu Şirket Kafa Kafaya Kıyaslama & Yatırım Portföyü Risk Analizi</span>
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 4px;">2 veya 3 şirketi tüm finansal rasyolarıyla yan yana kıyaslayın ve ağırlıklı portföy riskini anında hesaplayın</p>
            </div>
            <span id="portfolioRiskBadge" class="tag tag-low">Portföy Hazır</span>
        </div>
        <div class="sim-grid" style="grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));">
            <div class="control-group"><label>1. Şirket</label><select id="cmpCompany1"></select></div>
            <div class="control-group"><label>1. Ağırlık (%)</label><input type="number" id="cmpWeight1" value="40" min="0" max="100"></div>
            <div class="control-group"><label>2. Şirket</label><select id="cmpCompany2"></select></div>
            <div class="control-group"><label>2. Ağırlık (%)</label><input type="number" id="cmpWeight2" value="35" min="0" max="100"></div>
            <div class="control-group"><label>3. Şirket (İsteğe Bağlı)</label><select id="cmpCompany3"></select></div>
            <div class="control-group"><label>3. Ağırlık (%)</label><input type="number" id="cmpWeight3" value="25" min="0" max="100"></div>
        </div>
        <div style="display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin-bottom: 16px;">
            <button class="btn-primary" onclick="runComparisonAndPortfolio()">⚖️ Şirketleri Kıyasla ve Portföy Riskini Hesapla</button>
            <span id="compareWinnerText" style="font-size: 0.9rem; color: var(--accent-green); font-weight: 600;"></span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-bottom: 16px;">
            <div class="score-pill">
                <div class="lbl">Ağırlıklı Portföy Riski</div>
                <div class="val" id="valPortRisk" style="color: var(--accent-blue);">0.0 / 100</div>
            </div>
            <div class="score-pill">
                <div class="lbl">Portföy Ort. Altman Z</div>
                <div class="val" id="valPortAltman" style="color: var(--accent-green);">0.00</div>
            </div>
            <div class="score-pill">
                <div class="lbl">Sektör Çeşitlendirme Puanı</div>
                <div class="val" id="valPortDiv" style="color: var(--accent-indigo);">0 / 100</div>
            </div>
            <div class="score-pill">
                <div class="lbl">En Büyük Risk Kaynağı</div>
                <div class="val" id="valPortTopRisk" style="font-size: 1.05rem; color: var(--accent-amber);">-</div>
            </div>
        </div>
        <div id="portfolioAdviceBox" style="background: rgba(56,189,248,0.08); border: 1px solid rgba(56,189,248,0.25); border-radius: 10px; padding: 12px 16px; margin-bottom: 16px; font-size: 0.88rem; color: #e2e8f0;"></div>
        <div style="overflow-x: auto;">
            <table>
                <thead>
                    <tr id="compareTableHead">
                        <th>Finansal Gösterge</th>
                        <th>Şirket 1</th>
                        <th>Şirket 2</th>
                        <th>En İyi</th>
                    </tr>
                </thead>
                <tbody id="compareTableBody"></tbody>
            </table>
        </div>
    </div>

    <!-- Canlı Yeni Şirket Bilanço Simülatörü -->
    <div class="card" style="margin-bottom: 24px;">
        <div class="card-header">
            <span class="card-title">Canlı Bilanço & Gelir Tablosu Analiz Simülatörü (Yeni Şirket Testi)</span>
            <span style="font-size: 0.8rem; color: var(--text-muted);">Değerleri girip anlık sektör kıyaslaması ve anomali puanı üretebilirsiniz</span>
        </div>
        <div class="sim-grid">
            <div class="control-group"><label>Şirket Adı</label><input type="text" id="simName" value="Örnek Yeni Teknoloji A.Ş."></div>
            <div class="control-group"><label>Sektör</label><select id="simSector"></select></div>
            <div class="control-group"><label>Dönen Varlıklar (TL)</label><input type="number" id="simCurAssets" value="18000000"></div>
            <div class="control-group"><label>Stoklar (TL)</label><input type="number" id="simInventories" value="4000000"></div>
            <div class="control-group"><label>Nakit ve Benzerleri (TL)</label><input type="number" id="simCash" value="5000000"></div>
            <div class="control-group"><label>Toplam Varlıklar / Aktif (TL)</label><input type="number" id="simTotalAssets" value="40000000"></div>
            <div class="control-group"><label>Kısa Vadeli Borçlar (TL)</label><input type="number" id="simShortDebt" value="12000000"></div>
            <div class="control-group"><label>Toplam Borçlar (TL)</label><input type="number" id="simTotalDebt" value="22000000"></div>
            <div class="control-group"><label>Özkaynaklar (TL)</label><input type="number" id="simEquity" value="18000000"></div>
            <div class="control-group"><label>Net Satışlar (TL)</label><input type="number" id="simSales" value="50000000"></div>
            <div class="control-group"><label>Net Dönem Kârı (TL)</label><input type="number" id="simNetProfit" value="6000000"></div>
        </div>
        <div style="display: flex; gap: 16px; align-items: center; flex-wrap: wrap;">
            <button class="btn-primary" onclick="runLiveSimulation()">Analiz Et ve Sektörle Karşılaştır</button>
            <button class="btn-print" onclick="saveSimulatedCompanyToDB()">💾 Veritabanına Kalıcı Kaydet</button>
            <div id="simResultBox" style="font-size: 0.92rem; color: var(--accent-blue); font-weight: 600;"></div>
        </div>
    </div>

    <!-- Hafta 6 Yeni: Canlı CSV / JSON Dosya Yükleme Paneli -->
    <div class="card" style="margin-bottom: 24px;">
        <div class="card-header">
            <span class="card-title">📂 Canlı Dosya Yükleme (CSV / JSON) ve Veritabanı Güncelleme</span>
            <span style="font-size: 0.8rem; color: var(--text-muted);">Kendi mali tablonuzu seçip sisteme yükleyebilir, modelleri anlık yenileyebilirsiniz</span>
        </div>
        <div style="display: flex; gap: 16px; align-items: center; flex-wrap: wrap;">
            <input type="file" id="uploadFileInput" accept=".csv,.json" style="flex: 1; min-width: 240px;">
            <button class="btn-primary" onclick="uploadFinancialFile()">Dosyayı Sisteme Yükle ve Analiz Et</button>
        </div>
        <div id="uploadStatusBox" style="margin-top: 12px; font-size: 0.88rem; color: var(--text-muted);">
            Not: Canlı yükleme ve şirket silme işlemleri <code>python main.py --serve</code> sunucu modunda SQLite veritabanına kalıcı olarak işlenir.
        </div>
    </div>

    <!-- Tüm Şirketler Genel Sıralama Tablosu -->
    <div class="card">
        <div class="card-header" style="flex-wrap: wrap; gap: 10px;">
            <span class="card-title">Tüm Şirketler Sektörel Performans, Trend ve Hibrit Anomali Sıralaması</span>
            <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap;">
                <span id="tableMatchCount" class="tag tag-low">0 şirket</span>
                <button class="btn-print" style="padding: 6px 12px; font-size: 0.8rem;" onclick="exportFilteredReport('csv')">📥 CSV Rapor İndir</button>
                <button class="btn-print" style="padding: 6px 12px; font-size: 0.8rem;" onclick="exportFilteredReport('json')">📥 JSON Rapor İndir</button>
            </div>
        </div>
        <div class="controls-bar" style="margin-bottom: 14px; padding: 12px;">
            <div class="control-group" style="flex: 2; min-width: 190px;">
                <label for="tableSearchInput">Arama (Kod / Ad / Sektör)</label>
                <input type="text" id="tableSearchInput" placeholder="Örn: ASELS, Bilişim, Holding..." oninput="renderAllCompaniesTable()">
            </div>
            <div class="control-group">
                <label for="tableSectorFilter">Sektör</label>
                <select id="tableSectorFilter" onchange="renderAllCompaniesTable()">
                    <option value="ALL">Tüm Sektörler</option>
                </select>
            </div>
            <div class="control-group">
                <label for="tableGradeFilter">Kredi Notu</label>
                <select id="tableGradeFilter" onchange="renderAllCompaniesTable()">
                    <option value="ALL">Tümü</option>
                    <option value="AAA">AAA</option>
                    <option value="AA">AA</option>
                    <option value="A">A</option>
                    <option value="BBB">BBB</option>
                    <option value="BB">BB</option>
                    <option value="B">B</option>
                    <option value="CCC">CCC</option>
                </select>
            </div>
            <div class="control-group">
                <label for="tableSortSelect">Sıralama</label>
                <select id="tableSortSelect" onchange="renderAllCompaniesTable()">
                    <option value="risk:desc">Hibrit Risk (Yüksek → Düşük)</option>
                    <option value="risk:asc">Hibrit Risk (Düşük → Yüksek)</option>
                    <option value="credit:desc">Kredi Notu (En İyi)</option>
                    <option value="altman:desc">Altman Z-Score (En Yüksek)</option>
                    <option value="trend:desc">Trend Sağlık (En Yüksek)</option>
                    <option value="roe:desc">ROE (En Yüksek)</option>
                    <option value="name:asc">Şirket Adı (A → Z)</option>
                </select>
            </div>
        </div>
        <div style="overflow-x: auto;">
            <table>
                <thead>
                    <tr>
                        <th>Kod</th>
                        <th>Şirket Adı</th>
                        <th>Sektör</th>
                        <th>Cari Oran</th>
                        <th>Kaldıraç</th>
                        <th>Net Kâr M.</th>
                        <th>ROE</th>
                        <th>Altman Z</th>
                        <th>Kredi Notu</th>
                        <th>Trend Sağlık</th>
                        <th>Hibrit Risk</th>
                        <th>Risk Durumu</th>
                        <th>İşlem</th>
                    </tr>
                </thead>
                <tbody id="allCompaniesTableBody"></tbody>
            </table>
        </div>
    </div>
</div>

<script>
let DATA = {json_payload};
let API_CONNECTED = false;

async function tryConnectLiveAPI() {{
    if (!window.location.protocol.startsWith('http')) {{
        return false;
    }}
    try {{
        const healthRes = await fetch('/api/health');
        if (!healthRes.ok) return false;
        const health = await healthRes.json();
        const dashRes = await fetch('/api/dashboard-data');
        if (dashRes.ok) {{
            DATA = await dashRes.json();
            API_CONNECTED = true;
            const badge = document.getElementById('apiStatusBadge');
            badge.textContent = `🟢 Canlı REST API Aktif (v${{health.version}}) • SQLite Bağlı`;
            badge.style.background = 'rgba(16, 185, 129, 0.18)';
            badge.style.color = '#34d399';
            badge.style.borderColor = 'rgba(16, 185, 129, 0.45)';
            return true;
        }}
    }} catch (e) {{
        console.log('REST API ulaşılamadı, statik mod kullanılıyor.');
    }}
    return false;
}}

async function initDashboard() {{
    await tryConnectLiveAPI();
    const companies = DATA.companies;
    const sectors = Object.keys(DATA.sector_benchmarks);

    document.getElementById('kpiTotalCompanies').textContent = companies.length;
    document.getElementById('kpiTotalSectors').textContent = sectors.length;

    let totalRisk = 0;
    let critCount = 0;
    companies.forEach(c => {{
        const rep = DATA.hybrid_reports[c.code];
        if (rep) {{
            totalRisk += rep.hybrid_risk_score;
            if (rep.hybrid_risk_score >= 50) critCount++;
        }}
    }});
    document.getElementById('kpiAvgRisk').textContent = (totalRisk / (companies.length || 1)).toFixed(1);
    document.getElementById('kpiCriticalCount').textContent = critCount;

    const sectorSelect = document.getElementById('sectorSelect');
    const tableSectorFilter = document.getElementById('tableSectorFilter');
    const simSector = document.getElementById('simSector');
    sectorSelect.innerHTML = '<option value="ALL">Tüm Sektörler</option>';
    if (tableSectorFilter) tableSectorFilter.innerHTML = '<option value="ALL">Tüm Sektörler</option>';
    simSector.innerHTML = '';
    sectors.forEach(s => {{
        const opt = document.createElement('option');
        opt.value = s; opt.textContent = s;
        sectorSelect.appendChild(opt);

        if (tableSectorFilter) {{
            const optTable = document.createElement('option');
            optTable.value = s; optTable.textContent = s;
            tableSectorFilter.appendChild(optTable);
        }}

        const opt2 = document.createElement('option');
        opt2.value = s; opt2.textContent = s;
        simSector.appendChild(opt2);
    }});

    populateCompanySelect('ALL');
    populateCompareSelectors();
    renderAllCompaniesTable();
    renderSelectedCompany();
    runComparisonAndPortfolio();
}}

function populateCompanySelect(sectorFilter) {{
    const select = document.getElementById('companySelect');
    select.innerHTML = '';
    DATA.companies
        .filter(c => sectorFilter === 'ALL' || c.sector === sectorFilter)
        .forEach(c => {{
            const opt = document.createElement('option');
            opt.value = c.code;
            opt.textContent = `[${{c.code}}] ${{c.name}} (${{c.sector}})`;
            select.appendChild(opt);
        }});
}}

function onSectorFilterChange() {{
    const sec = document.getElementById('sectorSelect').value;
    populateCompanySelect(sec);
    renderSelectedCompany();
}}

function renderSelectedCompany() {{
    const code = document.getElementById('companySelect').value;
    if (!code) return;

    const comp = DATA.companies.find(c => c.code === code);
    const compReport = DATA.comparisons[code];
    const risk = DATA.hybrid_reports[code] || {{ hybrid_risk_score: 0, isolation_forest_score: 0, statistical_rule_score: 0, knn_outlier_score: 0, hybrid_risk_level: 'Normal', critical_flags: [], anomalies: [] }};
    const trend = DATA.trend_reports[code];
    const comm = DATA.commentaries[code];

    document.getElementById('selectedCompanyTitle').textContent = `${{comp.name}} [${{comp.code}}]`;
    document.getElementById('sectorNameLabel').textContent = `Sektör: ${{comp.sector}} (${{comp.period}})`;

    document.getElementById('valHybridScore').textContent = `${{risk.hybrid_risk_score.toFixed(1)}} / 100`;
    document.getElementById('valIfScore').textContent = `${{risk.isolation_forest_score.toFixed(1)}} / 100`;
    document.getElementById('valStatScore').textContent = `${{risk.statistical_rule_score.toFixed(1)}} / 100`;
    document.getElementById('valKnnScore').textContent = `${{risk.knn_outlier_score.toFixed(1)}} / 100`;

    const badge = document.getElementById('selectedRiskBadge');
    badge.textContent = risk.hybrid_risk_level;
    badge.className = 'tag ' + (risk.hybrid_risk_score >= 55 ? 'tag-high' : (risk.hybrid_risk_score >= 25 ? 'tag-med' : 'tag-low'));

    // Uyarı listesi
    const alertList = document.getElementById('anomalyAlertList');
    alertList.innerHTML = '';
    if (risk.critical_flags.length === 0 && risk.anomalies.length === 0) {{
        alertList.innerHTML = `<div class="alert-item alert-ok">✓ Şirketin tüm finansal oranları sektör normları ile uyumludur. Anomali tespit edilmedi.</div>`;
    }} else {{
        risk.critical_flags.forEach(f => {{
            alertList.innerHTML += `<div class="alert-item alert-critical"><strong>[Kritik Eşik İhlali]</strong> ${{f}}</div>`;
        }});
        risk.anomalies.forEach(a => {{
            alertList.innerHTML += `<div class="alert-item alert-warning"><strong>[Z-Skor Sapması: ${{a.metric}}]</strong> ${{a.message}} (Z: ${{a.z_score}})</div>`;
        }});
    }}

    // Rasyo Tablosu
    const tbody = document.getElementById('ratioTableBody');
    tbody.innerHTML = '';
    compReport.comparisons.forEach(item => {{
        const cVal = item.company_value !== null ? item.company_value.toFixed(4) : '-';
        const sMean = item.sector_mean !== null ? item.sector_mean.toFixed(4) : '-';
        const sMed = item.sector_median !== null ? item.sector_median.toFixed(4) : '-';
        const diff = item.diff_percentage !== null ? (item.diff_percentage > 0 ? '+' : '') + item.diff_percentage.toFixed(1) + '%' : '-';
        const z = item.z_score !== null ? (item.z_score > 0 ? '+' : '') + item.z_score.toFixed(2) : '-';
        const zColor = (item.z_score !== null && Math.abs(item.z_score) >= 1.5) ? 'color: #f87171; font-weight: 700;' : '';

        tbody.innerHTML += `
            <tr>
                <td>${{item.category.toUpperCase()}}</td>
                <td>${{item.metric.replace(/_/g, ' ').toUpperCase()}}</td>
                <td style="font-weight: 600;">${{cVal}}</td>
                <td>${{sMean}}</td>
                <td>${{sMed}}</td>
                <td>${{diff}}</td>
                <td style="${{zColor}}">${{z}}</td>
            </tr>
        `;
    }});

    // Akıllı Finansal Yorum Asistanı Render
    if (comm) {{
        document.getElementById('commentaryBrief').textContent = comm.executive_brief;
        const strUl = document.getElementById('commentaryStrengths');
        strUl.innerHTML = '';
        comm.strengths.forEach(s => {{ strUl.innerHTML += `<li class="str">${{s}}</li>`; }});

        const weakUl = document.getElementById('commentaryWeaknesses');
        weakUl.innerHTML = '';
        comm.weaknesses.forEach(w => {{ weakUl.innerHTML += `<li class="weak">${{w}}</li>`; }});

        document.getElementById('commentaryPeer').textContent = comm.peer_benchmarking;

        const recUl = document.getElementById('commentaryRecs');
        recUl.innerHTML = '';
        comm.recommendations.forEach(r => {{ recUl.innerHTML += `<li class="rec">${{r}}</li>`; }});

        const cBadge = document.getElementById('commentaryRiskBadge');
        cBadge.textContent = comm.risk_verdict;
        cBadge.className = 'tag ' + (risk.hybrid_risk_score >= 55 ? 'tag-high' : (risk.hybrid_risk_score >= 25 ? 'tag-med' : 'tag-low'));
    }}

    // DuPont & Kurumsal Kredi Notu Render (Hafta 9)
    const dup = (DATA.dupont_reports || {{}})[code];
    const cred = (DATA.credit_ratings || {{}})[code];
    if (cred) {{
        document.getElementById('valCreditGrade').textContent = cred.grade;
        document.getElementById('valCreditGrade').style.color = cred.color;
        document.getElementById('valCreditScoreSub').textContent = `Kredi Skoru: ${{cred.score.toFixed(1)}} / 100`;
        document.getElementById('valCreditTier').textContent = cred.tier;
        document.getElementById('valCreditOutlook').textContent = `Görünüm: ${{cred.outlook}} • ${{cred.label}}`;
        const crBadge = document.getElementById('creditRatingBadge');
        crBadge.textContent = `${{cred.grade}} (${{cred.score.toFixed(0)}}/100 • ${{cred.outlook}})`;
        crBadge.className = 'tag ' + cred.badge_class;
    }}
    if (dup) {{
        document.getElementById('valDupontMargin').textContent = dup.net_profit_margin !== null ? `%${{(dup.net_profit_margin * 100).toFixed(1)}}` : '-';
        document.getElementById('valDupontTurnover').textContent = dup.asset_turnover !== null ? `${{dup.asset_turnover.toFixed(2)}}x` : '-';
        document.getElementById('valDupontMultiplier').textContent = dup.equity_multiplier !== null ? `${{dup.equity_multiplier.toFixed(2)}}x` : 'Negatif Özk.';
        document.getElementById('valDupontRoe').textContent = dup.dupont_roe !== null ? `%${{(dup.dupont_roe * 100).toFixed(1)}}` : 'Geçersiz';
        document.getElementById('dupontDriverBox').innerHTML = `<strong>🔍 Ana Kârlılık Sürücüsü:</strong> ${{dup.primary_driver}}<br><span style="color:#cbd5e1;">${{dup.quality_note}}</span>`;
    }}

    // Trend & Altman Z-Score Render
    if (trend) {{
        document.getElementById('valTrendCagrSales').textContent = trend.cagr_sales !== null ? `%${{trend.cagr_sales.toFixed(1)}}` : 'N/A';
        document.getElementById('valTrendScore').textContent = `${{trend.trend_score.toFixed(1)}} / 100`;
        document.getElementById('valAltmanZ').textContent = trend.latest_altman.toFixed(2);
        document.getElementById('valAltmanZone').textContent = trend.latest_altman_zone;

        const tBadge = document.getElementById('trendTrajectoryBadge');
        tBadge.textContent = trend.trend_direction;
        tBadge.className = 'tag ' + (trend.trend_badge === 'POSITIVE' ? 'tag-low' : (trend.trend_badge === 'STABLE' ? 'tag-med' : 'tag-high'));

        const trendTbody = document.getElementById('trendPeriodsTableBody');
        trendTbody.innerHTML = '';
        trend.periods.forEach(p => {{
            const zTagCls = p.altman_status === 'SAFE' ? 'tag-low' : (p.altman_status === 'GRAY' ? 'tag-med' : 'tag-high');
            trendTbody.innerHTML += `
                <tr>
                    <td><strong>${{p.period}}</strong></td>
                    <td>₺${{(p.net_sales / 1000000).toFixed(1)}} M</td>
                    <td style="color: ${{p.net_profit >= 0 ? '#34d399' : '#f87171'}};">₺${{(p.net_profit / 1000000).toFixed(1)}} M</td>
                    <td>${{(p.current_ratio || 0).toFixed(2)}}</td>
                    <td>${{(p.financial_leverage || 0).toFixed(2)}}</td>
                    <td>%${{((p.net_profit_margin || 0) * 100).toFixed(1)}}</td>
                    <td><strong>${{p.altman_z.toFixed(2)}}</strong></td>
                    <td><span class="tag ${{zTagCls}}">${{p.altman_zone}}</span></td>
                </tr>
            `;
        }});
    }}

    drawRadarChart(compReport.comparisons);
    drawBarChart(compReport.comparisons);
    drawClusterScatterChart(code);
}}

function drawClusterScatterChart(selectedCode) {{
    const svg = document.getElementById('clusterSvg');
    const cardsEl = document.getElementById('clusterCardsContainer');
    if (!svg || !cardsEl) return;

    const cData = DATA.cluster_report;
    svg.innerHTML = '';
    cardsEl.innerHTML = '';
    if (!cData || !cData.points || cData.points.length === 0) {{
        cardsEl.innerHTML = '<div style="color: #94a3b8; font-size: 0.85rem;">Kümeleme verisi bulunamadı.</div>';
        return;
    }}

    document.getElementById('clusterSummaryBadge').textContent = `K-Means (k=${{cData.k}}) • ${{(cData.points || []).length}} Şirket`;

    const padL = 52, padR = 24, padT = 20, padB = 44;
    const W = 560, H = 330;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const toX = (val) => padL + (val / 100.0) * plotW;
    const toY = (val) => padT + plotH - (val / 100.0) * plotH;

    // Arka plan ızgara çizgileri
    [0, 25, 50, 75, 100].forEach(v => {{
        const gx = toX(v);
        const gy = toY(v);
        svg.innerHTML += `<line x1="${{gx}}" y1="${{padT}}" x2="${{gx}}" y2="${{padT + plotH}}" stroke="#1e293b" stroke-width="1"/>`;
        svg.innerHTML += `<line x1="${{padL}}" y1="${{gy}}" x2="${{padL + plotW}}" y2="${{gy}}" stroke="#1e293b" stroke-width="1"/>`;
        svg.innerHTML += `<text x="${{gx}}" y="${{padT + plotH + 16}}" fill="#64748b" font-size="10" text-anchor="middle">${{v}}</text>`;
        svg.innerHTML += `<text x="${{padL - 10}}" y="${{gy + 3}}" fill="#64748b" font-size="10" text-anchor="end">${{v}}</text>`;
    }});

    // Eksenler ve başlıklar
    svg.innerHTML += `<rect x="${{padL}}" y="${{padT}}" width="${{plotW}}" height="${{plotH}}" fill="none" stroke="#334155" stroke-width="1.2"/>`;
    svg.innerHTML += `<text x="${{padL + plotW / 2}}" y="${{H - 8}}" fill="#94a3b8" font-size="11" text-anchor="middle">${{cData.x_label || 'Finansal Dayanıklılık (0-100)'}}</text>`;
    svg.innerHTML += `<text x="15" y="${{padT + plotH / 2}}" fill="#94a3b8" font-size="11" text-anchor="middle" transform="rotate(-90 15 ${{padT + plotH / 2}})">${{cData.y_label || 'Kârlılık (0-100)'}}</text>`;

    // Küme merkez halkaları (centroid)
    (cData.clusters || []).forEach(cl => {{
        const cx = toX(cl.centroid_x);
        const cy = toY(cl.centroid_y);
        svg.innerHTML += `<circle cx="${{cx}}" cy="${{cy}}" r="24" fill="${{cl.color}}" fill-opacity="0.10" stroke="${{cl.color}}" stroke-dasharray="4,3" stroke-width="1.5"/>`;
    }});

    // Şirket noktaları
    cData.points.forEach(pt => {{
        const px = toX(pt.x);
        const py = toY(pt.y);
        const isSel = pt.code === selectedCode;
        if (isSel) {{
            svg.innerHTML += `<circle cx="${{px}}" cy="${{py}}" r="12" fill="none" stroke="#f8fafc" stroke-width="2"/>`;
        }}
        svg.innerHTML += `<circle cx="${{px}}" cy="${{py}}" r="${{isSel ? 8 : 6}}" fill="${{pt.color}}" stroke="#0f172a" stroke-width="1.5" style="cursor: pointer;" onclick="document.getElementById('companySelect').value='${{pt.code}}'; renderSelectedCompany();"><title>${{pt.name}} (${{pt.cluster_name}}) - X:${{pt.x}}, Y:${{pt.y}}</title></circle>`;
        svg.innerHTML += `<text x="${{px}}" y="${{py - 11}}" fill="${{isSel ? '#ffffff' : '#cbd5e1'}}" font-size="${{isSel ? 11 : 9.5}}" font-weight="${{isSel ? '700' : '500'}}" text-anchor="middle" style="cursor: pointer;" onclick="document.getElementById('companySelect').value='${{pt.code}}'; renderSelectedCompany();">${{pt.code.replace('_SIM', '')}}</text>`;
    }});

    // Sağ taraftaki küme özet kartları
    (cData.clusters || []).forEach(cl => {{
        const memberBadges = (cl.members || []).map(m =>
            `<span class="tag ${{cl.badge_class}}" style="margin: 2px; cursor: pointer;" onclick="document.getElementById('companySelect').value='${{m}}'; renderSelectedCompany();">${{m}}</span>`
        ).join('');
        cardsEl.innerHTML += `
            <div class="commentary-box" style="border-left: 4px solid ${{cl.color}};">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <strong style="color: ${{cl.color}}; font-size: 0.92rem;">${{cl.name}}</strong>
                    <span style="font-size: 0.78rem; color: #94a3b8;">${{cl.count}} şirket • Ort. Risk: ${{cl.avg_risk}}</span>
                </div>
                <div style="font-size: 0.78rem; color: #94a3b8; margin-bottom: 8px;">Merkez → Dayanıklılık: ${{cl.centroid_x}} | Kârlılık: ${{cl.centroid_y}}</div>
                <div>${{memberBadges}}</div>
            </div>
        `;
    }});
}}

function drawRadarChart(comparisons) {{
    const svg = document.getElementById('radarSvg');
    svg.innerHTML = '';
    const cx = 170, cy = 135, radius = 95;
    const metrics = [
        {{ key: 'current_ratio', label: 'Cari Oran' }},
        {{ key: 'acid_test_ratio', label: 'Asit-Test' }},
        {{ key: 'equity_ratio', label: 'Özkaynak Or.' }},
        {{ key: 'net_profit_margin', label: 'Net Kâr M.' }},
        {{ key: 'roa', label: 'ROA' }},
        {{ key: 'asset_turnover', label: 'Aktif Devir' }}
    ];

    const N = metrics.length;
    // Grid halkaları
    [0.25, 0.5, 0.75, 1.0].forEach(level => {{
        let pts = [];
        for (let i = 0; i < N; i++) {{
            const angle = (Math.PI * 2 * i) / N - Math.PI / 2;
            pts.push(`${{cx + radius * level * Math.cos(angle)}},${{cy + radius * level * Math.sin(angle)}}`);
        }}
        svg.innerHTML += `<polygon points="${{pts.join(' ')}}" fill="none" stroke="#334155" stroke-width="1"/>`;
    }});

    let compPts = [], secPts = [];
    metrics.forEach((m, i) => {{
        const angle = (Math.PI * 2 * i) / N - Math.PI / 2;
        const xEnd = cx + radius * Math.cos(angle);
        const yEnd = cy + radius * Math.sin(angle);
        svg.innerHTML += `<line x1="${{cx}}" y1="${{cy}}" x2="${{xEnd}}" y2="${{yEnd}}" stroke="#334155" stroke-width="1"/>`;

        const lx = cx + (radius + 24) * Math.cos(angle);
        const ly = cy + (radius + 16) * Math.sin(angle);
        svg.innerHTML += `<text x="${{lx}}" y="${{ly}}" fill="#94a3b8" font-size="10" text-anchor="middle" dominant-baseline="middle">${{m.label}}</text>`;

        const found = comparisons.find(c => c.metric === m.key) || {{ company_value: 0, sector_mean: 1 }};
        const cVal = found.company_value || 0;
        const sVal = found.sector_mean || 0.1;

        let ratio = sVal !== 0 ? (cVal / Math.abs(sVal)) * 0.60 : 0.5;
        if (cVal < 0) ratio = 0.12;
        const normComp = Math.min(1.0, Math.max(0.1, ratio));
        const normSec = 0.60;

        compPts.push(`${{cx + radius * normComp * Math.cos(angle)}},${{cy + radius * normComp * Math.sin(angle)}}`);
        secPts.push(`${{cx + radius * normSec * Math.cos(angle)}},${{cy + radius * normSec * Math.sin(angle)}}`);
    }});

    svg.innerHTML += `<polygon points="${{secPts.join(' ')}}" fill="rgba(245, 158, 11, 0.18)" stroke="#f59e0b" stroke-width="2"/>`;
    svg.innerHTML += `<polygon points="${{compPts.join(' ')}}" fill="rgba(56, 189, 248, 0.28)" stroke="#38bdf8" stroke-width="2.5"/>`;
}}

function drawBarChart(comparisons) {{
    const svg = document.getElementById('barSvg');
    svg.innerHTML = '';
    const keys = ['current_ratio', 'financial_leverage', 'net_profit_margin', 'roa', 'roe', 'asset_turnover'];
    const labels = ['Cari Oran', 'Kaldıraç', 'Net Kâr M.', 'ROA', 'ROE', 'Aktif Devir'];

    const chartH = 180, baseY = 195, startX = 45, groupW = 102;
    svg.innerHTML += `<line x1="30" y1="${{baseY}}" x2="660" y2="${{baseY}}" stroke="#475569" stroke-width="1.5"/>`;

    keys.forEach((k, idx) => {{
        const item = comparisons.find(c => c.metric === k) || {{ company_value: 0, sector_mean: 0 }};
        const cVal = item.company_value || 0;
        const sVal = item.sector_mean || 0;
        const maxLocal = Math.max(Math.abs(cVal), Math.abs(sVal), 0.5);

        const cH = Math.min(150, (Math.abs(cVal) / maxLocal) * 120);
        const sH = Math.min(150, (Math.abs(sVal) / maxLocal) * 120);

        const x = startX + idx * groupW;
        const cColor = cVal < 0 ? '#ef4444' : '#38bdf8';

        svg.innerHTML += `<rect x="${{x}}" y="${{baseY - cH}}" width="26" height="${{cH}}" fill="${{cColor}}" rx="4"/>`;
        svg.innerHTML += `<rect x="${{x + 30}}" y="${{baseY - sH}}" width="26" height="${{sH}}" fill="#f59e0b" rx="4"/>`;

        svg.innerHTML += `<text x="${{x + 13}}" y="${{baseY - cH - 6}}" fill="#e2e8f0" font-size="10" text-anchor="middle">${{cVal.toFixed(2)}}</text>`;
        svg.innerHTML += `<text x="${{x + 43}}" y="${{baseY - sH - 6}}" fill="#94a3b8" font-size="10" text-anchor="middle">${{sVal.toFixed(2)}}</text>`;
        svg.innerHTML += `<text x="${{x + 28}}" y="${{baseY + 18}}" fill="#cbd5e1" font-size="11" text-anchor="middle">${{labels[idx]}}</text>`;
    }});
}}

function getTableFilterState() {{
    const q = (document.getElementById('tableSearchInput')?.value || '').trim();
    const sector = document.getElementById('tableSectorFilter')?.value || 'ALL';
    const grade = document.getElementById('tableGradeFilter')?.value || 'ALL';
    const sortVal = document.getElementById('tableSortSelect')?.value || 'risk:desc';
    const [sortBy, order] = sortVal.split(':');
    return {{ q, sector, grade, sortBy, order }};
}}

function getFilteredSummaryRows() {{
    const {{ q, sector, grade, sortBy, order }} = getTableFilterState();
    const qLower = q.toLowerCase();

    const rows = DATA.companies.map(c => {{
        const rep = DATA.hybrid_reports[c.code] || {{ hybrid_risk_score: 0, hybrid_risk_level: 'Normal' }};
        const comp = (DATA.comparisons[c.code] || {{ comparisons: [] }}).comparisons;
        const trend = DATA.trend_reports[c.code] || {{ trend_score: 50, trend_direction: 'Stabil', latest_altman: 0 }};
        const cred = (DATA.credit_ratings || {{}})[c.code] || {{ grade: '-', score: 0, badge_class: 'tag-med' }};
        const dupont = (DATA.dupont_reports || {{}})[c.code] || {{ dominant_driver: '-' }};

        const getVal = (m) => {{
            const f = comp.find(x => x.metric === m);
            return f && f.company_value !== null ? f.company_value : 0;
        }};

        return {{
            code: c.code,
            name: c.name,
            sector: c.sector,
            period: c.period,
            current_ratio: getVal('current_ratio'),
            financial_leverage: getVal('financial_leverage'),
            net_profit_margin: getVal('net_profit_margin') * 100,
            roe: getVal('roe') * 100,
            altman_z: trend.latest_altman || 0,
            credit_grade: cred.grade || '-',
            credit_score: cred.score || 0,
            credit_badge: cred.badge_class || 'tag-med',
            dupont_driver: dupont.dominant_driver || '-',
            trend_score: trend.trend_score || 0,
            hybrid_risk_score: rep.hybrid_risk_score || 0,
            hybrid_risk_level: rep.hybrid_risk_level || 'Normal'
        }};
    }}).filter(row => {{
        if (qLower) {{
            const hay = `${{row.code}} ${{row.name}} ${{row.sector}} ${{row.credit_grade}}`.toLowerCase();
            if (!hay.includes(qLower)) return false;
        }}
        if (sector !== 'ALL' && row.sector !== sector) return false;
        if (grade !== 'ALL' && row.credit_grade !== grade) return false;
        return true;
    }});

    const mult = order === 'desc' ? -1 : 1;
    rows.sort((a, b) => {{
        if (sortBy === 'name') return a.name.localeCompare(b.name, 'tr') * mult;
        if (sortBy === 'credit') return (a.credit_score - b.credit_score) * mult;
        if (sortBy === 'altman') return (a.altman_z - b.altman_z) * mult;
        if (sortBy === 'trend') return (a.trend_score - b.trend_score) * mult;
        if (sortBy === 'roe') return (a.roe - b.roe) * mult;
        return (a.hybrid_risk_score - b.hybrid_risk_score) * mult;
    }});

    return rows;
}}

function renderAllCompaniesTable() {{
    const tbody = document.getElementById('allCompaniesTableBody');
    const countEl = document.getElementById('tableMatchCount');
    tbody.innerHTML = '';

    const rows = getFilteredSummaryRows();
    if (countEl) countEl.textContent = `${{rows.length}} / ${{DATA.companies.length}} şirket`;

    if (rows.length === 0) {{
        tbody.innerHTML = '<tr><td colspan="13" style="text-align:center; color: var(--text-muted); padding: 18px;">Filtreye uygun şirket bulunamadı.</td></tr>';
        return;
    }}

    rows.forEach(r => {{
        const tagCls = r.hybrid_risk_score >= 55 ? 'tag-high' : (r.hybrid_risk_score >= 25 ? 'tag-med' : 'tag-low');
        const trendCls = r.trend_score >= 70 ? 'tag-low' : (r.trend_score >= 45 ? 'tag-med' : 'tag-high');

        tbody.innerHTML += `
            <tr style="cursor: pointer;" onclick="document.getElementById('companySelect').value='${{r.code}}'; renderSelectedCompany();">
                <td><strong>${{r.code}}</strong></td>
                <td>${{r.name}}</td>
                <td>${{r.sector}}</td>
                <td>${{r.current_ratio.toFixed(2)}}</td>
                <td>${{r.financial_leverage.toFixed(2)}}</td>
                <td>%${{r.net_profit_margin.toFixed(1)}}</td>
                <td>%${{r.roe.toFixed(1)}}</td>
                <td><strong>${{r.altman_z.toFixed(2)}}</strong></td>
                <td><span class="tag ${{r.credit_badge}}"><strong>${{r.credit_grade}}</strong></span></td>
                <td><span class="tag ${{trendCls}}">${{r.trend_score.toFixed(0)}}/100</span></td>
                <td><strong>${{r.hybrid_risk_score.toFixed(1)}} / 100</strong></td>
                <td><span class="tag ${{tagCls}}">${{r.hybrid_risk_level}}</span></td>
                <td><button class="btn-print" style="padding: 4px 10px; font-size: 0.75rem;" onclick="event.stopPropagation(); deleteCompanyFromDB('${{r.code}}');">🗑️ Sil</button></td>
            </tr>
        `;
    }});
}}

function exportFilteredReport(format) {{
    const {{ q, sector, grade, sortBy, order }} = getTableFilterState();
    if (API_CONNECTED) {{
        const params = new URLSearchParams({{ format, sort: sortBy, order }});
        if (q) params.set('q', q);
        if (sector && sector !== 'ALL') params.set('sector', sector);
        if (grade && grade !== 'ALL') params.set('grade', grade);
        window.location.href = `/api/export?${{params.toString()}}`;
        return;
    }}

    const rows = getFilteredSummaryRows();
    let content = '';
    let mime = 'text/plain;charset=utf-8';
    let filename = `finansal_analiz_raporu.${{format}}`;

    if (format === 'json') {{
        mime = 'application/json;charset=utf-8';
        content = JSON.stringify({{
            meta: {{ mode: 'offline-static', filters: {{ q, sector, grade, sortBy, order }} }},
            total_records: rows.length,
            companies: rows
        }}, null, 2);
    }} else {{
        mime = 'text/csv;charset=utf-8';
        const headers = ['Kod','Şirket Adı','Sektör','Dönem','Cari Oran','Finansal Kaldıraç','Net Kâr Marjı (%)','ROE (%)','Altman Z-Score','Kredi Notu','Kredi Puanı','DuPont Ana Sürücü','Trend Sağlık Puanı','Hibrit Risk Puanı','Risk Seviyesi'];
        const csvLines = [headers.join(',')];
        rows.forEach(r => {{
            const vals = [
                r.code, r.name, r.sector, r.period,
                r.current_ratio.toFixed(2), r.financial_leverage.toFixed(2),
                r.net_profit_margin.toFixed(2), r.roe.toFixed(2),
                r.altman_z.toFixed(2), r.credit_grade, r.credit_score.toFixed(1),
                r.dupont_driver, r.trend_score.toFixed(1), r.hybrid_risk_score.toFixed(1),
                r.hybrid_risk_level
            ].map(v => `"${{String(v).replace(/"/g, '""')}}"`);
            csvLines.push(vals.join(','));
        }});
        content = '\\uFEFF' + csvLines.join('\\n');
    }}

    const blob = new Blob([content], {{ type: mime }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
}}

async function refreshDashboardFromAPI() {{
    const dashRes = await fetch('/api/dashboard-data');
    if (!dashRes.ok) return;
    DATA = await dashRes.json();
    const companies = DATA.companies;
    const sectors = Object.keys(DATA.sector_benchmarks);
    document.getElementById('kpiTotalCompanies').textContent = companies.length;
    document.getElementById('kpiTotalSectors').textContent = sectors.length;
    let totalRisk = 0, critCount = 0;
    companies.forEach(c => {{
        const rep = DATA.hybrid_reports[c.code];
        if (rep) {{
            totalRisk += rep.hybrid_risk_score;
            if (rep.hybrid_risk_score >= 50) critCount++;
        }}
    }});
    document.getElementById('kpiAvgRisk').textContent = (totalRisk / (companies.length || 1)).toFixed(1);
    document.getElementById('kpiCriticalCount').textContent = critCount;

    const sectorSelect = document.getElementById('sectorSelect');
    const simSector = document.getElementById('simSector');
    sectorSelect.innerHTML = '<option value="ALL">Tüm Sektörler</option>';
    simSector.innerHTML = '';
    sectors.forEach(s => {{
        const opt = document.createElement('option'); opt.value = s; opt.textContent = s; sectorSelect.appendChild(opt);
        const opt2 = document.createElement('option'); opt2.value = s; opt2.textContent = s; simSector.appendChild(opt2);
    }});
    populateCompanySelect('ALL');
    populateCompareSelectors();
    renderAllCompaniesTable();
    renderSelectedCompany();
    runComparisonAndPortfolio();
}}

async function uploadFinancialFile() {{
    const statusBox = document.getElementById('uploadStatusBox');
    if (!API_CONNECTED) {{
        statusBox.style.color = '#fbbf24';
        statusBox.textContent = '⚠ Canlı dosya yükleme için sunucuyu "python main.py --serve" komutuyla başlatıp http://127.0.0.1:8080 üzerinden açmalısınız.';
        return;
    }}
    const fileInput = document.getElementById('uploadFileInput');
    if (!fileInput.files || !fileInput.files.length) {{
        statusBox.style.color = '#f87171';
        statusBox.textContent = 'Lütfen önce bir .csv veya .json dosyası seçiniz.';
        return;
    }}
    const file = fileInput.files[0];
    const ext = file.name.split('.').pop().toLowerCase();
    const content = await file.text();
    statusBox.style.color = '#38bdf8';
    statusBox.textContent = '⏳ Dosya doğrulanıyor, veritabanına işleniyor ve modeller yenileniyor...';
    try {{
        const res = await fetch('/api/upload', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{ format: ext, content: content }})
        }});
        const result = await res.json();
        if (!res.ok) {{
            statusBox.style.color = '#f87171';
            statusBox.textContent = '❌ Hata: ' + (result.error || 'Dosya yüklenemedi.');
            return;
        }}
        await refreshDashboardFromAPI();
        statusBox.style.color = '#34d399';
        statusBox.textContent = `✅ ${{result.uploaded_records}} kayıt başarıyla SQLite veritabanına eklendi (${{result.company_codes.join(', ')}}). Tüm grafikler ve ML modelleri güncellendi!`;
    }} catch (err) {{
        statusBox.style.color = '#f87171';
        statusBox.textContent = '❌ Sunucu bağlantı hatası: ' + err.message;
    }}
}}

async function saveSimulatedCompanyToDB() {{
    const box = document.getElementById('simResultBox');
    if (!API_CONNECTED) {{
        box.textContent = '⚠ Veritabanına kalıcı kaydetmek için "python main.py --serve" sunucu modunu kullanın.';
        return;
    }}
    const name = document.getElementById('simName').value || 'Yeni Şirket A.Ş.';
    const code = prompt('Yeni şirket için kısa borsa kodu giriniz (ör. YENI_AS):', 'YENI_AS');
    if (!code) return;
    const payload = {{
        code: code.trim().toUpperCase(),
        name: name,
        sector: document.getElementById('simSector').value,
        current_assets: parseFloat(document.getElementById('simCurAssets').value) || 0,
        inventories: parseFloat(document.getElementById('simInventories').value) || 0,
        cash: parseFloat(document.getElementById('simCash').value) || 0,
        total_assets: parseFloat(document.getElementById('simTotalAssets').value) || 1,
        short_term_debt: parseFloat(document.getElementById('simShortDebt').value) || 1,
        total_debt: parseFloat(document.getElementById('simTotalDebt').value) || 0,
        equity: parseFloat(document.getElementById('simEquity').value) || 1,
        net_sales: parseFloat(document.getElementById('simSales').value) || 1,
        net_profit: parseFloat(document.getElementById('simNetProfit').value) || 0
    }};
    const res = await fetch('/api/companies', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify(payload)
    }});
    const data = await res.json();
    if (res.ok) {{
        await refreshDashboardFromAPI();
        box.textContent = `✅ [${{data.code}}] ${{data.name}} veritabanına kalıcı olarak kaydedildi ve analiz yenilendi!`;
    }} else {{
        box.textContent = '❌ Kaydetme hatası: ' + (data.error || 'Bilinmeyen hata');
    }}
}}

async function deleteCompanyFromDB(code) {{
    if (!API_CONNECTED) {{
        alert('Şirket silme işlemi için sunucuyu "python main.py --serve" ile başlatınız.');
        return;
    }}
    if (!confirm(`${{code}} kodlu şirketi ve tüm geçmiş kayıtlarını silmek istediğinize emin misiniz?`)) return;
    const res = await fetch(`/api/companies/${{encodeURIComponent(code)}}`, {{ method: 'DELETE' }});
    if (res.ok) {{
        await refreshDashboardFromAPI();
    }}
}}

async function runLiveSimulation() {{
    const name = document.getElementById('simName').value || 'Simülasyon A.Ş.';
    const sector = document.getElementById('simSector').value;
    const curAssets = parseFloat(document.getElementById('simCurAssets').value) || 0;
    const inv = parseFloat(document.getElementById('simInventories').value) || 0;
    const cash = parseFloat(document.getElementById('simCash').value) || 0;
    const totalAssets = parseFloat(document.getElementById('simTotalAssets').value) || 1;
    const shortDebt = parseFloat(document.getElementById('simShortDebt').value) || 1;
    const totalDebt = parseFloat(document.getElementById('simTotalDebt').value) || 0;
    const equity = parseFloat(document.getElementById('simEquity').value) || 1;
    const sales = parseFloat(document.getElementById('simSales').value) || 1;
    const netProfit = parseFloat(document.getElementById('simNetProfit').value) || 0;

    const box = document.getElementById('simResultBox');

    if (API_CONNECTED) {{
        try {{
            box.textContent = '⏳ Python Backend REST API üzerinde analiz ediliyor...';
            const res = await fetch('/api/analyze', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{
                    name, sector,
                    current_assets: curAssets,
                    inventories: inv,
                    cash: cash,
                    total_assets: totalAssets,
                    short_term_debt: shortDebt,
                    total_debt: totalDebt,
                    equity: equity,
                    net_sales: sales,
                    net_profit: netProfit
                }})
            }});
            const apiData = await res.json();
            if (res.ok) {{
                const rLiq = apiData.ratios.liquidity;
                const rLev = apiData.ratios.leverage;
                const rProf = apiData.ratios.profitability;
                const alt = apiData.altman;
                const risk = apiData.risk_report;
                const sBench = apiData.sector_benchmarks;
                const secCurStr = sBench.current_ratio_mean ? sBench.current_ratio_mean.toFixed(2) : '-';
                const secLevStr = sBench.financial_leverage_mean ? sBench.financial_leverage_mean.toFixed(2) : '-';
                box.innerHTML = `[REST API: ${{apiData.name}}] Cari Oran: ${{(rLiq.current_ratio || 0).toFixed(2)}} (Sektör: ${{secCurStr}}) | Kaldıraç: ${{(rLev.financial_leverage || 0).toFixed(2)}} (Sektör: ${{secLevStr}}) | Net Kâr Marjı: %${{((rProf.net_profit_margin || 0)*100).toFixed(1)}} | Altman Z: ${{alt.z_score.toFixed(2)}} (${{alt.zone}}) | Python Risk Skoru: ${{risk.risk_score.toFixed(1)}}/100<br><span style="color: #94a3b8; font-weight: 400; font-size: 0.85rem;">💬 Özet: ${{apiData.commentary.executive_brief}}</span>`;
                return;
            }}
        }} catch (err) {{
            console.warn('API simülasyonu başarısız, yerel hesaplamaya geçiliyor:', err);
        }}
    }}

    const curRatio = curAssets / shortDebt;
    const acidRatio = (curAssets - inv) / shortDebt;
    const lev = totalDebt / totalAssets;
    const npm = netProfit / sales;

    let penalty = 0;
    let flags = [];
    if (curRatio < 1.0) {{ penalty += 20; flags.push('Cari Oran < 1.0'); }}
    if (acidRatio < 0.6) {{ penalty += 10; flags.push('Asit-Test < 0.6'); }}
    if (lev > 0.80) {{ penalty += 20; flags.push('Yüksek Borçluluk (>%80)'); }}
    if (equity < 0) {{ penalty += 25; flags.push('Negatif Özkaynak'); }}
    if (npm < -0.05) {{ penalty += 15; flags.push('Net Zarar'); }}

    const bench = DATA.sector_benchmarks[sector] || {{}};
    const secCur = (bench['liquidity.current_ratio'] || {{}}).mean || 1.5;
    const secLev = (bench['leverage.financial_leverage'] || {{}}).mean || 0.5;

    const flagText = flags.length > 0 ? `Uyarılar: ${{flags.join(', ')}}` : 'Finansal göstergeler dengeli.';
    box.innerHTML = `[${{name}}] Cari Oran: ${{curRatio.toFixed(2)}} (Sektör: ${{secCur.toFixed(2)}}) | Kaldıraç: ${{lev.toFixed(2)}} (Sektör: ${{secLev.toFixed(2)}}) | Net Kâr Marjı: %${{(npm*100).toFixed(1)}} | Tahmini Risk Puanı: ${{Math.min(100, penalty)}}/100 (${{flagText}})`;
}}

window.addEventListener('DOMContentLoaded', initDashboard);

function populateCompareSelectors() {{
    const s1 = document.getElementById('cmpCompany1');
    const s2 = document.getElementById('cmpCompany2');
    const s3 = document.getElementById('cmpCompany3');
    if (!s1 || !s2 || !s3) return;
    s1.innerHTML = '';
    s2.innerHTML = '';
    s3.innerHTML = '<option value="">-- Seçilmedi (2 Şirket) --</option>';
    DATA.companies.forEach((c) => {{
        const label = `[${{c.code}}] ${{c.name}}`;
        [s1, s2, s3].forEach((sel) => {{
            const opt = document.createElement('option');
            opt.value = c.code;
            opt.textContent = label;
            sel.appendChild(opt);
        }});
    }});
    if (DATA.companies.length >= 1) s1.value = DATA.companies[0].code;
    if (DATA.companies.length >= 2) s2.value = DATA.companies[1].code;
    if (DATA.companies.length >= 3) s3.value = DATA.companies[2].code;
}}

function formatCompareValue(val, fmt) {{
    if (val === null || val === undefined) return '-';
    if (fmt === 'pct') return '%' + (val * 100).toFixed(1);
    if (fmt === 'score') return val.toFixed(1) + ' / 100';
    return val.toFixed(2);
}}

function computeLocalComparison(codes) {{
    const metricDefs = [
        {{ key: 'current_ratio', label: 'Cari Oran', higher: true, fmt: 'ratio' }},
        {{ key: 'acid_test_ratio', label: 'Asit-Test Oranı', higher: true, fmt: 'ratio' }},
        {{ key: 'financial_leverage', label: 'Finansal Kaldıraç', higher: false, fmt: 'ratio' }},
        {{ key: 'equity_ratio', label: 'Özkaynak Oranı', higher: true, fmt: 'pct' }},
        {{ key: 'net_profit_margin', label: 'Net Kâr Marjı', higher: true, fmt: 'pct' }},
        {{ key: 'roe', label: 'Özkaynak Kârlılığı (ROE)', higher: true, fmt: 'pct' }},
        {{ key: 'roa', label: 'Aktif Kârlılığı (ROA)', higher: true, fmt: 'pct' }},
        {{ key: 'altman_z', label: 'Altman Z-Score', higher: true, fmt: 'ratio' }},
        {{ key: 'hybrid_risk_score', label: 'Hibrit Risk Puanı', higher: false, fmt: 'score' }}
    ];
    const winCounts = {{}};
    codes.forEach(c => winCounts[c] = 0);
    const companies = codes.map(c => DATA.companies.find(x => x.code === c)).filter(Boolean);
    const metrics = metricDefs.map(m => {{
        const values = {{}};
        codes.forEach(code => {{
            if (m.key === 'hybrid_risk_score') {{
                values[code] = (DATA.hybrid_reports[code] || {{}}).hybrid_risk_score ?? 0;
            }} else if (m.key === 'altman_z') {{
                values[code] = (DATA.trend_reports[code] || {{}}).latest_altman ?? 0;
            }} else {{
                const arr = (DATA.comparisons[code] || {{}}).comparisons || [];
                const found = arr.find(x => x.metric === m.key);
                values[code] = found ? found.company_value : null;
            }}
        }});
        const valid = codes.filter(c => values[c] !== null && values[c] !== undefined);
        let best = null;
        if (valid.length) {{
            best = valid.reduce((a, b) => (m.higher ? (values[b] > values[a] ? b : a) : (values[b] < values[a] ? b : a)));
            winCounts[best] += 1;
        }}
        return {{ key: m.key, label: m.label, format: m.fmt, values, best_code: best }};
    }});
    const winner = codes.reduce((a, b) => winCounts[b] > winCounts[a] ? b : a);
    const wComp = DATA.companies.find(x => x.code === winner);
    return {{ compared_codes: codes, companies, metrics, win_counts: winCounts, overall_winner: winner, overall_winner_name: wComp ? wComp.name : winner }};
}}

function computeLocalPortfolio(allocations) {{
    const totalW = allocations.reduce((s, a) => s + a.weight, 0) || 1;
    let wRisk = 0, wAlt = 0, hhiC = 0;
    const secW = {{}};
    let topCode = allocations[0].code, topContrib = -1;
    allocations.forEach(a => {{
        const w = a.weight / totalW;
        const comp = DATA.companies.find(x => x.code === a.code);
        const r = (DATA.hybrid_reports[a.code] || {{}}).hybrid_risk_score || 0;
        const alt = (DATA.trend_reports[a.code] || {{}}).latest_altman || 0;
        const contrib = r * w;
        if (contrib > topContrib) {{ topContrib = contrib; topCode = a.code; }}
        wRisk += contrib;
        wAlt += alt * w;
        hhiC += w * w;
        if (comp) secW[comp.sector] = (secW[comp.sector] || 0) + w;
    }});
    const hhiS = Object.values(secW).reduce((s, v) => s + v * v, 0);
    const divScore = Math.max(0, Math.min(100, ((1 - hhiC) * 60 + (1 - hhiS) * 40) * 1.45));
    const level = wRisk >= 55 ? 'Yüksek Riskli Portföy' : (wRisk >= 28 ? 'Orta Riskli / Dengeli Portföy' : 'Düşük Riskli / Güvenli Portföy');
    const badge = wRisk >= 55 ? 'tag-high' : (wRisk >= 28 ? 'tag-med' : 'tag-low');
    const secSummary = Object.entries(secW).map(([k, v]) => `${{k}} (%${{(v*100).toFixed(0)}})`).join(' · ');
    return {{
        weighted_hybrid_risk: wRisk,
        weighted_altman_z: wAlt,
        diversification_score: divScore,
        top_risk_contributor: topCode,
        portfolio_risk_level: level,
        badge_class: badge,
        advice: `Sektör Dağılımı: ${{secSummary}}. En yüksek risk katkısı ${{topCode}} pozisyonundan gelmektedir.`
    }};
}}

async function runComparisonAndPortfolio() {{
    const c1 = document.getElementById('cmpCompany1')?.value;
    const c2 = document.getElementById('cmpCompany2')?.value;
    const c3 = document.getElementById('cmpCompany3')?.value;
    const w1 = parseFloat(document.getElementById('cmpWeight1')?.value) || 0;
    const w2 = parseFloat(document.getElementById('cmpWeight2')?.value) || 0;
    const w3 = parseFloat(document.getElementById('cmpWeight3')?.value) || 0;

    const rawPairs = [[c1, w1], [c2, w2], [c3, w3]].filter(([c]) => c);
    const codes = [];
    const allocations = [];
    rawPairs.forEach(([c, w]) => {{
        if (!codes.includes(c)) {{
            codes.push(c);
            allocations.push({{ code: c, weight: w > 0 ? w : 10 }});
        }}
    }});
    if (codes.length < 2) {{
        document.getElementById('compareWinnerText').textContent = '⚠ Lütfen en az 2 farklı şirket seçiniz.';
        return;
    }}

    let cmpData, portData;
    if (API_CONNECTED) {{
        try {{
            const [r1, r2] = await Promise.all([
                fetch('/api/compare', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ codes }}) }}),
                fetch('/api/portfolio', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ allocations }}) }})
            ]);
            if (r1.ok && r2.ok) {{
                cmpData = await r1.json();
                portData = await r2.json();
            }}
        }} catch (e) {{
            console.warn('Kıyaslama API çağrısı başarısız, yerel hesaplama kullanılıyor:', e);
        }}
    }}
    if (!cmpData) cmpData = computeLocalComparison(codes);
    if (!portData) portData = computeLocalPortfolio(allocations);

    document.getElementById('compareWinnerText').textContent = `🏆 Genel Kıyaslama Lideri: ${{cmpData.overall_winner_name}} [${{cmpData.overall_winner}}] (${{cmpData.win_counts[cmpData.overall_winner]}} / ${{cmpData.metrics.length}} metrikte lider)`;
    document.getElementById('valPortRisk').textContent = `${{portData.weighted_hybrid_risk.toFixed(1)}} / 100`;
    document.getElementById('valPortAltman').textContent = portData.weighted_altman_z.toFixed(2);
    document.getElementById('valPortDiv').textContent = `${{portData.diversification_score.toFixed(1)}} / 100`;
    document.getElementById('valPortTopRisk').textContent = portData.top_risk_contributor;
    const pBadge = document.getElementById('portfolioRiskBadge');
    pBadge.textContent = portData.portfolio_risk_level;
    pBadge.className = 'tag ' + (portData.badge_class || 'tag-low');
    document.getElementById('portfolioAdviceBox').textContent = '💼 Portföy Özeti: ' + portData.advice;

    const head = document.getElementById('compareTableHead');
    head.innerHTML = '<th>Finansal Gösterge</th>' + cmpData.compared_codes.map(c => `<th>${{c}}</th>`).join('') + '<th>Lider</th>';
    const tbody = document.getElementById('compareTableBody');
    tbody.innerHTML = '';
    cmpData.metrics.forEach(m => {{
        const cols = cmpData.compared_codes.map(c => {{
            const isBest = m.best_code === c;
            const style = isBest ? 'color: #34d399; font-weight: 700;' : '';
            return `<td style="${{style}}">${{formatCompareValue(m.values[c], m.format)}}${{isBest ? ' 🏆' : ''}}</td>`;
        }}).join('');
        tbody.innerHTML += `<tr><td><strong>${{m.label}}</strong></td>${{cols}}<td><span class="tag tag-low">${{m.best_code || '-'}}</span></td></tr>`;
    }});
}}
</script>
</body>
</html>
"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        return os.path.abspath(output_path)

    @staticmethod
    def serve_dashboard(port: int = 8080, db_path: str = "financial_analysis.db"):
        """Canlı REST API ve Web Dashboard sunucusunu başlatır."""
        from src.api_server import create_api_server
        static_dir = os.path.dirname(os.path.abspath("dashboard.html")) or "."
        server = create_api_server(host="127.0.0.1", port=port, db_path=db_path, static_dir=static_dir)
        print(f"Canlı REST API & Web Dashboard sunucusu başlatıldı: http://127.0.0.1:{port}/dashboard.html")
        print(f"API Sağlık Kontrolü: http://127.0.0.1:{port}/api/health")
        server.serve_forever()
