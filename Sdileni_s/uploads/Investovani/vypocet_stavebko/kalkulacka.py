import csv
import os

def format_czk(amount):
    return f"{amount:,.0f} Kč".replace(",", " ")

# Základní parametry
STAVEBKO_START = 230000
SPORAK_START = 290000
CELKOVY_KAPITAL = STAVEBKO_START + SPORAK_START
ROKU = 6
DAN = 0.15
INFLACE = 0.025 # 2.5% průměrná inflace p.a.

# Výpočet koeficientu inflace za 6 let pro diskontování na dnešní peníze
# (Kolik musíš mít za 6 let peněz, aby sis mohl koupit to stejné jako dnes za 1 Kč)
KOEFICIENT_INFLACE = (1 + INFLACE) ** ROKU

def urok_sporak(zustatek):
    limit = 500000
    if zustatek <= limit:
        hruby = zustatek * 0.04
    else:
        hruby = (limit * 0.04) + ((zustatek - limit) * 0.035)
    return hruby * (1 - DAN)

def uroky_portfolio(zustatek, vklad_mesicne, p_a_vynos, uplatnit_dan=False):
    vynos_zaklad = zustatek * p_a_vynos
    if uplatnit_dan: vynos_zaklad *= (1 - DAN)
    
    vynos_vklady = (vklad_mesicne * 12) * (p_a_vynos / 2)
    if uplatnit_dan: vynos_vklady *= (1 - DAN)
    
    return vynos_zaklad + vynos_vklady

def kalkulacka_stare_stavebko():
    stav_st = STAVEBKO_START
    stav_sp = SPORAK_START
    for _ in range(ROKU):
        stav_st += (stav_st * 0.015) * (1 - DAN) - 350
        stav_sp += urok_sporak(stav_sp)
    return { "Celkem": stav_st + stav_sp, "Sporak": stav_sp, "Jine": stav_st, "Jine_Nazev": "Zůstatek staré Stavebko" }

def kalkulacka_jen_sporak():
    stav_sp = CELKOVY_KAPITAL
    for _ in range(ROKU):
        stav_sp += urok_sporak(stav_sp)
    return { "Celkem": stav_sp, "Sporak": stav_sp, "Jine": 0, "Jine_Nazev": "-" }

def kalkulacka_nova_strategie(stavebko_urok, poplatek, extra_statni_bonus=0, extra_urok_bonus=0, zastropovani_bonusu=float('inf')):
    stav_sp = CELKOVY_KAPITAL
    stav_st = 0
    vklad_ss = 20000
    for _ in range(ROKU):
        stav_sp -= vklad_ss
        stav_st += vklad_ss
        
        urok_ss = stav_st * stavebko_urok
        stav_st += urok_ss * (1 - DAN)
        
        if extra_urok_bonus > 0:
            castka_k_uroceni = min(stav_st, zastropovani_bonusu)
            stav_st += (castka_k_uroceni * extra_urok_bonus) * (1 - DAN)
            
        stav_sp += urok_sporak(stav_sp)
        stav_st -= poplatek
        stav_st += 1000 + extra_statni_bonus
    return { "Celkem": stav_st + stav_sp, "Sporak": stav_sp, "Jine": stav_st, "Jine_Nazev": "Nové Stavebko" }

def kalkulacka_pravidelna(pocatecni_vklad, vklad_mesicne, p_a_vynos, uplatnit_dan, nazev_nastroje):
    stav_sp = CELKOVY_KAPITAL - pocatecni_vklad
    stav_nastroj = pocatecni_vklad
    rocni_odliv = vklad_mesicne * 12
    
    for _ in range(ROKU):
        stav_sp -= rocni_odliv
        stav_sp += urok_sporak(stav_sp)
        prirustek = uroky_portfolio(stav_nastroj, vklad_mesicne, p_a_vynos, uplatnit_dan)
        stav_nastroj += rocni_odliv + prirustek
        
    return { "Celkem": stav_sp + stav_nastroj, "Sporak": stav_sp, "Jine": stav_nastroj, "Jine_Nazev": nazev_nastroje }

def kalkulacka_stavebko_a_sp500(stavebko_urok, poplatek):
    stav_sp = CELKOVY_KAPITAL
    stav_st = 0
    stav_sp500 = 0
    
    vklad_ss = 20000
    vklad_mesic_sp500 = 1500
    rocni_odliv_sp500 = vklad_mesic_sp500 * 12
    
    for _ in range(ROKU):
        stav_sp -= vklad_ss
        stav_sp -= rocni_odliv_sp500
        
        stav_st += vklad_ss
        stav_st += (stav_st * stavebko_urok) * (1 - DAN) - poplatek + 1000
        stav_sp += urok_sporak(stav_sp)
        stav_sp500 += rocni_odliv_sp500 + uroky_portfolio(stav_sp500, vklad_mesic_sp500, 0.08, False)
        
    return { "Celkem": stav_sp + stav_st + stav_sp500, "Sporak": stav_sp, "Jine": stav_st + stav_sp500, "Jine_Nazev": "Stavebko + S&P500" }

scenare = []

scenare.append({
    "Nazev": "D1: S&P 500 (Pouze 3000/měsíc)",
    "Riziko": 65,
    "Hodnoceni": "Vyšší volatilita akcií, ale dlouhodobý historický růst. Vyhlazuje jí průměrování 3000 Kč a držený základ na Spořáku.",
    "Data": kalkulacka_pravidelna(0, 3000, 0.08, False, "Zůstatek ETF S&P 500")
})

scenare.append({
    "Nazev": "F1: S&P 500 Vylepšená (Start 30k + 3000/měs.)",
    "Riziko": 68,
    "Hodnoceni": "Maličko vyšší riziko, protože vrháš 30 000 ihned na startu na trh. Vynáší ale suverénně dlouhodobě nejvíc peněz s ošetřením časového testu proti daním.",
    "Data": kalkulacka_pravidelna(30000, 3000, 0.08, False, "Zůstatek vylepšené S&P 500")
})

scenare.append({
    "Nazev": "F2: Státní Dluhopisy (Start 30k + 3000/měs.)",
    "Riziko": 15,
    "Hodnoceni": "Státní dluhopisy ČR jsou brány za prakticky bezrizikové, jediné riziko tkví v případném zmrazení úrokových plateb ČR. Sráží ho 15% daň.",
    "Data": kalkulacka_pravidelna(30000, 3000, 0.045, True, "Zůstatek dluhopisů")
})

scenare.append({
    "Nazev": "E: Státní dluhopisy (Jednorázově vše 520k)",
    "Riziko": 20,
    "Hodnoceni": "Mírně rizikové uvážení v tom, že uzamkneš celých 520k ihned bez rozvržení nákupů u státu. Nulová mobilita peněz na dlouhé roky dopředu.",
    "Data": kalkulacka_pravidelna(CELKOVY_KAPITAL, 0, 0.045, True, "Dluhopisy 100%")
})

scenare.append({
    "Nazev": "F3: Kombinace RSTS Stavebko + S&P 500",
    "Riziko": 32,
    "Hodnoceni": "Skvěle středně konzervativní diverzifikace rozdělením rizik.",
    "Data": kalkulacka_stavebko_a_sp500(0.033, 396)
})

scenare.append({
    "Nazev": "C1: Spořák + Nové stavebko MONETA",
    "Riziko": 10,
    "Hodnoceni": "Velmi bezpečné peníze pojištěné u jedné banky státem, malinkaté riziko spočívá v ukončení bonusů marketingu a snížení atraktivity.",
    "Data": kalkulacka_nova_strategie(0.022, 324, extra_statni_bonus=1000)
})

scenare.append({
    "Nazev": "C2: Spořák + Nové stavebko RSTS",
    "Riziko": 10,
    "Hodnoceni": "Klasické uložení peněz pojištěných fondem na banku, bezpečné.",
    "Data": kalkulacka_nova_strategie(0.033, 396)
})

scenare.append({
    "Nazev": "B: Vše na Spořák (Bez vázání)",
    "Riziko": 5,
    "Hodnoceni": "Maximální dostupnost všech 520 000 ihned k výběru. Jediné bezpečné riziko: Banka může kdykoliv skokově srazit na 0 p.a. úrok klesne-li repo sazba.",
    "Data": kalkulacka_jen_sporak()
})

scenare.append({
    "Nazev": "A: Nechám staré stavebko RSTS",
    "Riziko": 95,
    "Hodnoceni": "Jistota finanční ZTRÁTY OPROTI INFLACI! Se sžíravým 1,5% vkladovým úrokem tě reálné zdražování cen produktů a služeb na 6 let zcela převálcuje.",
    "Data": kalkulacka_stare_stavebko()
})

# Připravení atributu pro reálnou kupní sílu
for s in scenare:
    aktualni_konecna = s["Data"]["Celkem"]
    s["Realu_Kupni_Sila"] = aktualni_konecna / KOEFICIENT_INFLACE
    s["Zisk_Nominalni"] = aktualni_konecna - CELKOVY_KAPITAL

scenare.sort(key=lambda x: x["Data"]["Celkem"], reverse=True)

out_dir = "/home/nik/Plocha/Investovani/vypocet_stavebko"

csv_path = os.path.join(out_dir, "Detailni_Rozpad_pro_Google_Drive.csv")
with open(csv_path, "w", encoding="utf-8-sig", newline="") as cv:
    writer = csv.writer(cv, delimiter=";")
    writer.writerow([
        "POŘADÍ", "NÁZEV STRATEGIE", "MÍRA RIZIKA (%)", "NOMINÁLNÍ ZISK (Kč)", 
        "REÁLNÁ KUPNÍ SÍLA PO INFLACI (Kč)", "KONEČNÝ ZŮSTATEK PENĚZ (Kč)"
    ])
    for i, s in enumerate(scenare):
        writer.writerow([
            i+1, s['Nazev'], f"{s['Riziko']} %", format_czk(s["Zisk_Nominalni"]),
            format_czk(s["Realu_Kupni_Sila"]), format_czk(s["Data"]["Celkem"])
        ])

# Vygenerujeme obří a nabušený interaktivní HTML Report
html_path = os.path.join(out_dir, "Interaktivni_Report_Investice.html")
html_content = f"""<!DOCTYPE html>
<html lang="cs">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ULTIMÁTNÍ INVESTIČNÍ ANALÝZA</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {{ --primary: #2c3e50; --accent: #3498db; --success: #2ecc71; --danger: #e74c3c; --warning: #f1c40f; }}
        body {{ font-family: 'Segoe UI', system-ui, sans-serif; background-color: #f8f9fa; color: #333; margin: 0; padding: 30px; line-height: 1.6; }}
        .container {{ max-width: 1500px; margin: auto; background: white; padding: 50px; border-radius: 20px; box-shadow: 0 10px 40px rgba(0,0,0,0.08); }}
        h1 {{ text-align: center; color: var(--primary); margin-bottom: 10px; font-size: 3em; font-weight: 800; letter-spacing: -1px; }}
        h3 {{ text-align: center; color: #7f8c8d; font-weight: 400; font-size: 1.5em; margin-bottom: 50px; }}
        
        .infopanel {{ display: flex; justify-content: space-around; background: #fdfefe; border: 2px solid #ecf0f1; border-radius: 15px; padding: 30px; margin-bottom: 50px; }}
        .infobox {{ text-align: center; }}
        .infobox i {{ font-size: 2.5em; color: var(--accent); margin-bottom: 15px; display: block; }}
        .infobox .val {{ font-size: 2em; font-weight: bold; color: var(--primary); }}
        .infobox .desc {{ font-size: 1.1em; color: #7f8c8d; text-transform: uppercase; letter-spacing: 1px; }}
        
        /* Interaktivní Sortovatelná Tabulka */
        .controls {{ display: flex; justify-content: flex-end; margin-bottom: 15px; gap: 15px; }}
        button {{ padding: 10px 20px; font-size: 1.1em; cursor: pointer; border: none; border-radius: 8px; font-weight: bold; background: #ecf0f1; color: var(--primary); transition: 0.2s; }}
        button:hover {{ background: var(--primary); color: white; }}
        button i {{ margin-right: 8px; }}
        input[type="range"] {{ width: 200px; }}
        
        table {{ width: 100%; border-collapse: separate; border-spacing: 0; margin-bottom: 50px; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }}
        th {{ background-color: var(--primary); color: white; padding: 25px; text-align: left; font-size: 1.2em; position: sticky; top: 0; cursor: pointer; user-select: none; transition: background 0.3s; }}
        th:hover {{ background-color: #34495e; }}
        th i {{ margin-left: 8px; font-size: 0.8em; color: rgba(255,255,255,0.7); }}
        td {{ padding: 25px; border-bottom: 1px solid #ecf0f1; font-size: 1.3em; background: white; }}
        tr:hover td {{ background-color: #f8f9fa; }}
        
        .risk-badge {{ padding: 6px 12px; border-radius: 20px; font-size: 0.85em; font-weight: bold; display: inline-block; color: white; }}
        
        .real-val {{ color: var(--danger); font-weight: 600; display: block; margin-top: 5px; font-size: 0.85em; }}
        .chart-container {{ position: relative; height: 650px; width: 100%; margin-bottom: 60px; }}
    </style>
</head>
<body>

<div class="container">
    <h1><i class="fas fa-chart-line" style="color:#3498db; margin-right:15px;"></i>Interaktivní Investiční Přehled</h1>
    <h3>Kompletní a interaktivnější srovnání 9 variant (včetně fixovaného S&P startovacího vkladu a Dluhopisů)</h3>

    <div class="infopanel">
        <div class="infobox">
            <i class="fas fa-piggy-bank"></i>
            <div class="val">520 000 Kč</div>
            <div class="desc">Vložený Kapitál</div>
        </div>
        <div class="infobox">
            <i class="fas fa-hourglass-half"></i>
            <div class="val">6 Let</div>
            <div class="desc">Investiční Horizont</div>
        </div>
        <div class="infobox" style="border-left: 2px dashed #ecf0f1; padding-left: 40px;">
            <i class="fas fa-fire-alt" style="color: #e74c3c;"></i>
            <div class="val" id="infValue">2.5 %</div>
            <div class="desc">Započtená Inflace p.a.</div>
        </div>
        <div class="infobox">
            <i class="fas fa-shopping-cart" style="color: #2ecc71;"></i>
            <div class="val" id="kupniCil">603 040 Kč</div>
            <div class="desc">Kupní Síla k dnešku neztrácí hodnotu jen pokud na konci naspoříte přes tohle!</div>
        </div>
    </div>

    <!-- Sloupkový Graf (D3 / Chart.js) -->
    <div class="chart-container">
        <canvas id="mainChart"></canvas>
    </div>

    <div class="controls">
        <button onclick="sortTable(4, true)"><i class="fas fa-sort-amount-down"></i> Seřadit dle Čistých Peněz</button>
        <button onclick="sortTable(1, true)"><i class="fas fa-shield-alt"></i> Seřadit dle Bezpečnosti</button>
        <button onclick="sortTable(1, false)"><i class="fas fa-skull-crossbones"></i> Seřadit dle Rizika</button>
    </div>

    <table id="dataTable">
        <thead>
            <tr>
                <th onclick="sortTable(0, true)">Strategie a Popis <i class="fas fa-sort"></i></th>
                <th onclick="sortTable(1, true)">Rizikovost <i class="fas fa-sort"></i></th>
                <th onclick="sortTable(2, true)">Konečný Zůstatek v Bankách <i class="fas fa-sort"></i></th>
                <th onclick="sortTable(3, true)">Znehodnocená kupní síla peněz (inflací zítřka) <i class="fas fa-sort"></i></th>
                <th onclick="sortTable(4, true)">Nominální čistý zisk <i class="fas fa-sort"></i></th>
            </tr>
        </thead>
        <tbody>
"""

for s in scenare:
    risk_color = "#2ecc71" if s["Riziko"] < 20 else ("#f39c12" if s["Riziko"] < 60 else "#e74c3c")
    html_content += f"""
            <tr>
                <td style="width:35%;">
                    <strong style="color: var(--primary); font-size: 1.1em;">{s['Nazev']}</strong>
                    <div style="font-size:0.75em; color:#7f8c8d; margin-top:8px; line-height: 1.4;">{s['Hodnoceni']}</div>
                </td>
                <td data-sort="{s['Riziko']}">
                    <span class="risk-badge" style="background-color: {risk_color};"><i class="fas fa-exclamation-triangle" style="margin-right:5px;"></i> {s['Riziko']} %</span>
                </td>
                <td data-sort="{s['Data']['Celkem']}">
                    <strong style="font-size: 1.2em; color: #2c3e50;">{format_czk(s["Data"]["Celkem"])}</strong>
                </td>
                <td data-sort="{s['Realu_Kupni_Sila']}">
                    <span style="color: #8e44ad; font-weight: bold;"><i class="fas fa-shopping-basket" style="margin-right:8px;"></i> {format_czk(s['Realu_Kupni_Sila'])}</span>
                    <div class="real-val">Opravdová "utratitelná" hodnota vůči dnešku v Kč</div>
                </td>
                <td data-sort="{s['Zisk_Nominalni']}" style="color: #27ae60; font-weight: bold;">
                    +{format_czk(s["Zisk_Nominalni"])}
                </td>
            </tr>
"""

html_content += """
        </tbody>
    </table>
</div>

<script>
    // DATA PRO GRAF Z PYTHONU
    const labels = [""" + ", ".join([f"'{s['Nazev'].split(':')[0]}'" for s in scenare]) + """];
    const ziskData = [""" + ", ".join([str(round(s["Data"]["Celkem"] - CELKOVY_KAPITAL)) for s in scenare]) + """];
    const riskData = [""" + ", ".join([str(s["Riziko"]) for s in scenare]) + """];

    document.addEventListener("DOMContentLoaded", function() {
        const ctx = document.getElementById('mainChart').getContext('2d');
        window.myChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Vydělaný Čistý Nominální Zisk za 6 Let (v Kč)',
                        data: ziskData,
                        backgroundColor: '#3498db',
                        yAxisID: 'y'
                    },
                    {
                        type: 'line',
                        label: 'Míra Rizika (%) - Volatilita Nástroje',
                        data: riskData,
                        borderColor: '#e74c3c',
                        backgroundColor: '#e74c3c',
                        borderWidth: 4,
                        pointRadius: 6,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: { display: true, text: 'Vztah Výnosnosti (Kč) vs Rizika (%)', font: { size: 24, family: 'Segoe UI' } },
                    tooltip: { titleFont: { size: 16 }, bodyFont: { size: 14 } }
                },
                scales: {
                    y: { 
                        type: 'linear', display: true, position: 'left',
                        title: { display: true, text: 'Zisk v CZK', font: { size: 14 } },
                        ticks: { font: { size: 14 }, callback: function(value) { return value.toLocaleString('cs-CZ') + ' Kč'; } }
                    },
                    y1: { 
                        type: 'linear', display: true, position: 'right',
                        title: { display: true, text: 'Riziko ztráty hodnoty / kolísání (%)', font: { size: 14 } },
                        grid: { drawOnChartArea: false },
                        ticks: { font: { size: 14 }, callback: function(value) { return value + ' %'; } }
                    },
                    x: { ticks: { font: { size: 14, weight: 'bold' } } }
                }
            }
        });
    });

    // SORTING TABLES LOGIKA V JS!
    let currentSortCol = -1;
    let asc = true;
    function sortTable(colIndex, forceDesc = null) {
        const table = document.getElementById("dataTable");
        const tbody = table.tBodies[0];
        const rows = Array.from(tbody.rows);

        if (forceDesc !== null) { asc = !forceDesc; }
        else { asc = (currentSortCol === colIndex) ? !asc : false; }
        currentSortCol = colIndex;

        rows.sort((a, b) => {
            const aValStr = a.cells[colIndex].getAttribute("data-sort") || a.cells[colIndex].innerText;
            const bValStr = b.cells[colIndex].getAttribute("data-sort") || b.cells[colIndex].innerText;
            
            const aVal = parseFloat(aValStr.replace(/ /g, '').replace('Kč',''));
            const bVal = parseFloat(bValStr.replace(/ /g, '').replace('Kč',''));

            if (!isNaN(aVal) && !isNaN(bVal)) {
                return asc ? aVal - bVal : bVal - aVal;
            }
            return asc ? aValStr.localeCompare(bValStr) : bValStr.localeCompare(aValStr);
        });

        rows.forEach(row => tbody.appendChild(row));
    }
</script>
</body>
</html>
"""

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)
