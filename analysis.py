"""Türkiye elektrik görünümü — rapordaki sayısal analizler ve grafikler.

Kullanım: python analysis.py "/ham/veri/klasoru" outputs
"""
from pathlib import Path
import argparse
import hashlib
import warnings

import numpy as np
import pandas as pd
import openpyxl

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
YEARLY = "release_generation_yearly_global.csv"
MONTHLY = "release_generation_monthly_global.csv"
SOURCE = "Electricity source"
VALUE = "Generation (TWh)"
YEARS = list(range(2015, 2026))
TECHNOLOGIES = ["Coal", "Gas", "Hydro", "Wind", "Solar"]


def one_file(folder, pattern):
    """Tek bir girdi seç; birden fazla sürüm varsa sessizce seçim yapma."""
    files = sorted(folder.glob(pattern))
    if len(files) != 1:
        raise ValueError(f"{pattern}: 1 dosya bekleniyor, {len(files)} bulundu: {folder}")
    return files[0]


def identify_inputs(raw):
    raw = Path(raw)
    files = {"yearly": raw / YEARLY, "monthly": raw / MONTHLY,
             "population": one_file(raw, "Cins*.xlsx")}
    for year in range(2019, 2026):
        files[f"teias_{year}"] = one_file(raw, f"{year}*.xlsx")
    for f in files.values():
        if not f.is_file():
            raise FileNotFoundError(f)
    return files


def sha256(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot_check(files):
    """Arşivden farklı veri sürümlerini açık biçimde bildir."""
    reference = pd.read_csv(DATA / "input_manifest.csv").set_index("role")
    records = []
    for role, path in files.items():
        digest = sha256(path)
        matches = digest == reference.loc[role, "sha256"]
        if not matches:
            warnings.warn(f"{role}: veri sürümü rapor arşivinden farklı; sonuç değişebilir.")
        records.append({"role": role, "filename": path.name, "sha256": digest,
                        "matches_report_archive": bool(matches)})
    return pd.DataFrame(records).set_index("role")


def require_index(frame, expected, name):
    if list(frame.index) != list(expected):
        raise ValueError(f"{name}: beklenen dönemler {list(expected)}, bulunan {list(frame.index)}")


def load_inputs(raw):
    files = identify_inputs(raw)
    y = pd.read_csv(files["yearly"])
    m = pd.read_csv(files["monthly"], parse_dates=["Date"])
    raw_pop = pd.read_excel(files["population"], header=1)
    pop = raw_pop.loc[pd.to_numeric(raw_pop["Yıl"], errors="coerce").notna(), ["Yıl", "Toplam"]].copy()
    pop["Yıl"] = pop["Yıl"].astype(int)
    pop["Toplam"] = pd.to_numeric(pop["Toplam"], errors="raise")
    pop = pop.set_index("Yıl")["Toplam"].reindex(YEARS)
    if pop.isna().any() or (pop <= 0).any():
        raise ValueError("TÜİK nüfus serisinde eksik/geçersiz yıl var.")

    # TEİAŞ: Kaynaklara Göre sekmesi, İngilizce satır etiketi, O sütunu (GWh).
    rows = []
    for year in range(2019, 2026):
        wb = openpyxl.load_workbook(files[f"teias_{year}"], data_only=True, read_only=True)
        try:
            sheet = wb["Kaynaklara Göre"]
            totals = {str(r[1]).strip(): r[14] / 1000 for r in sheet.values
                      if len(r) > 14 and isinstance(r[14], (int, float))}
            rows.append({
                "Year": year, "TEIAS_demand": totals["GROSS DEMAND"],
                "TEIAS_generation": totals["GROSS GENERATION"],
                "TEIAS_coal": totals["Hard Coal + Imported Coal"] + totals["Lignite"],
                "TEIAS_gas": totals["Naturl Gas +Lng"], "TEIAS_hydro": totals["HYDRO"],
                # 2019–2024'te bazı kaynaklar birlikte raporlanır, eksik güneş sıfır değildir.
                "TEIAS_solar": totals.get("SOLAR", np.nan),
            })
        finally:
            wb.close()
    teias = pd.DataFrame(rows).set_index("Year")
    sectors = pd.read_csv(DATA / "sector_shares_tuik_tedas.csv").set_index("year")
    return y, m, pop, teias, sectors, snapshot_check(files)


def pct_change(first, last):
    return (last / first - 1) * 100


def annual_analysis(y, pop):
    tr = y.loc[y["ISO 3 code"].eq("TUR") & y.Year.between(2015, 2025)]
    # Pivot, her yıl/kaynak için tek kayıt gerektirir; yinelenen satırları sessizce toplamaz.
    g = tr.pivot(index="Year", columns=SOURCE, values=VALUE).sort_index()
    w = y.loc[y.Area.eq("World") & y.Year.between(2015, 2025) & y[SOURCE].eq("Demand")].set_index("Year")[VALUE].sort_index()
    require_index(g, YEARS, "Türkiye yıllık")
    require_index(w, YEARS, "Dünya yıllık")
    demand = pd.DataFrame({"Turkey_TWh": g.Demand, "World_TWh": w, "Population": pop})
    demand.index.name = "Year"
    demand["kWh_per_person"] = demand.Turkey_TWh * 1e9 / demand.Population
    demand["Turkey_index"] = demand.Turkey_TWh / demand.Turkey_TWh.iloc[0] * 100
    demand["World_index"] = demand.World_TWh / demand.World_TWh.iloc[0] * 100
    demand["Turkey_yoy_pct"] = demand.Turkey_TWh.pct_change(fill_method=None) * 100
    demand["World_yoy_pct"] = demand.World_TWh.pct_change(fill_method=None) * 100
    comparison = demand.loc[[2015, 2025], ["Population", "kWh_per_person", "Turkey_TWh"]].T
    comparison["change_pct"] = pct_change(comparison[2015], comparison[2025])
    comparison.index.name = "metric"
    return tr, g, demand, comparison


def sector_analysis(sector_input):
    """TÜİK/TEDAŞ net tüketim ve yuvarlanmış paylardan yaklaşık sektör TWh."""
    sectors = sector_input.drop(columns="net_consumption_gwh")
    net_twh = sector_input["net_consumption_gwh"] / 1000
    volume = sectors.mul(net_twh, axis=0) / 100
    # Yüzde paylar yuvarlanmış olduğundan toplamları tam %100 olmak zorunda değil.
    if (sectors.sum(axis=1).sub(100).abs() > 0.5).any():
        raise ValueError("Sektör paylarının toplamı %100'den beklenmedik ölçüde uzak.")
    wide = volume.add_suffix("_approx_TWh").join(sectors.add_suffix("_share_pct"))
    wide.insert(0, "net_consumption_TWh", net_twh)
    change = pd.DataFrame({"2022_approx_TWh": volume.loc[2022], "2024_approx_TWh": volume.loc[2024]})
    change["change_TWh"] = change["2024_approx_TWh"] - change["2022_approx_TWh"]
    change["change_pct"] = pct_change(change["2022_approx_TWh"], change["2024_approx_TWh"])
    change["contribution_to_net_consumption_growth_pct"] = change["change_TWh"] / (net_twh.loc[2024] - net_twh.loc[2022]) * 100
    return wide, change, volume


def generation_analysis(tr, g):
    # Toplam üretime alt kalem ve toplulaştırılmış satırlar bir arada eklenmez.
    mix = g[TECHNOLOGIES].copy()
    mix["Other"] = g["Total generation"] - mix.sum(axis=1)
    mix["Total generation"] = g["Total generation"]
    components = TECHNOLOGIES + ["Other"]
    changes = pd.DataFrame({"2015_TWh": mix.loc[2015, components],
                            "2025_TWh": mix.loc[2025, components]})
    changes["change_TWh"] = changes["2025_TWh"] - changes["2015_TWh"]
    changes["contribution_to_total_growth_pct"] = changes["change_TWh"] / (g.loc[2025, "Total generation"] - g.loc[2015, "Total generation"]) * 100
    shares = g[["Fossil", "Renewables", "Wind and solar"]].add_suffix("_TWh")
    for col in ["Fossil", "Renewables", "Wind and solar"]:
        shares[f"{col}_share_pct"] = g[col] / g["Total generation"] * 100
    cap = tr.pivot(index="Year", columns=SOURCE, values="Capacity (GW)").sort_index()[TECHNOLOGIES]
    em = tr.loc[tr[SOURCE].eq("Total generation")].set_index("Year")[["Emissions (MtCO2e)", "Emissions intensity (gCO2e/kWh)"]].sort_index()
    return mix, changes, shares, cap, em


def monthly_analysis(m):
    tm = m.loc[m["ISO 3 code"].eq("TUR")].copy()
    tm["Year"], tm["Month"] = tm.Date.dt.year, tm.Date.dt.month
    mm = tm.loc[tm.Year.isin([2025, 2026]) & tm.Month.le(10)]
    if mm.duplicated(["Year", "Month", SOURCE]).any():
        raise ValueError("Aylık veri: yinelenen yıl/ay/kaynak kaydı.")
    coverage = mm.groupby(["Year", SOURCE]).Month.agg(lambda x: set(x))
    if not coverage.map(lambda x: x == set(range(1, 11))).all():
        raise ValueError("2025 ve 2026 için eşit Ocak–Ekim kapsamı yok.")
    totals = mm.groupby([SOURCE, "Year"])[VALUE].sum().unstack()
    if totals[[2025, 2026]].isna().any().any():
        raise ValueError("Aylık kaynak kapsamı yıllar arasında farklı.")
    totals["change_pct"] = pct_change(totals[2025], totals[2026])
    totals["change_TWh"] = totals[2026] - totals[2025]
    month_demand = mm.loc[mm[SOURCE].eq("Demand")].pivot(index="Month", columns="Year", values=VALUE)
    month_demand["change_pct"] = pct_change(month_demand[2025], month_demand[2026])
    hist = tm.loc[tm[SOURCE].eq("Demand")].set_index("Date")[VALUE].sort_index()
    yoy = hist.to_frame("Demand_TWh")
    # Tarih eşleştirmesi: 12 satır önce varsayımı yerine aynı ayın önceki yılı.
    prior = hist.copy()
    prior.index = prior.index + pd.DateOffset(years=1)
    yoy["previous_year_TWh"] = prior.reindex(yoy.index)
    yoy["yoy_pct"] = pct_change(yoy["previous_year_TWh"], yoy["Demand_TWh"])
    shares = pd.DataFrame(index=[2025, 2026])
    for src in ["Fossil", "Renewables", "Wind and solar"]:
        shares[f"{src}_TWh"] = totals.loc[src, [2025, 2026]]
        shares[f"{src}_share_pct"] = totals.loc[src, [2025, 2026]] / totals.loc["Total generation", [2025, 2026]] * 100
    annual_monthly = tm.loc[tm[SOURCE].eq("Demand") & tm.Year.eq(2025), VALUE].sum()
    return totals, month_demand, yoy, shares, annual_monthly


def teias_analysis(teias, g):
    t = teias.copy()
    t["Ember_demand"] = g.Demand
    t["difference"] = t.TEIAS_demand - t.Ember_demand
    t["difference_pct_of_TEIAS"] = t.difference / t.TEIAS_demand * 100
    t["TEIAS_yoy_pct"] = t.TEIAS_demand.pct_change(fill_method=None) * 100
    t["Ember_yoy_pct"] = t.Ember_demand.pct_change(fill_method=None) * 100
    for label, e in [("generation", "Total generation"), ("coal", "Coal"), ("gas", "Gas"), ("hydro", "Hydro"), ("solar", "Solar")]:
        t[f"Ember_{label}"] = g[e]
        t[f"difference_{label}_TWh"] = t[f"TEIAS_{label}"] - t[f"Ember_{label}"]
    gen = t[[c for c in t if c.startswith(("TEIAS_", "Ember_", "difference_")) and any(k in c for k in ["generation", "coal", "gas", "hydro", "solar"])]]
    return t, gen


def calculate(inputs):
    y, m, pop, teias, sector_input, versions = inputs
    tr, g, annual, population = annual_analysis(y, pop)
    sectors, sector_change, volume = sector_analysis(sector_input)
    mix, changes, shares, capacity, emissions = generation_analysis(tr, g)
    monthly, monthly_demand, yoy, monthly_shares, annual_monthly = monthly_analysis(m)
    t, teias_generation = teias_analysis(teias, g)
    hydro_gas = g[["Hydro", "Gas", "Demand"]].copy()

    # Şekil ve metinlerde öne çıkan hesaplar da ayrı bir denetlenebilir tabloda.
    metrics = {
        "turkey_demand_growth_pct": pct_change(annual.Turkey_TWh.iloc[0], annual.Turkey_TWh.iloc[-1]),
        "world_demand_growth_pct": pct_change(annual.World_TWh.iloc[0], annual.World_TWh.iloc[-1]),
        "population_growth_pct": population.loc["Population", "change_pct"],
        "per_capita_growth_pct": population.loc["kWh_per_person", "change_pct"],
        "wind_solar_share_2025_pct": shares.loc[2025, "Wind and solar_share_pct"],
        "fossil_share_2015_pct": shares.loc[2015, "Fossil_share_pct"],
        "fossil_share_2025_pct": shares.loc[2025, "Fossil_share_pct"],
        "total_generation_growth_TWh": mix.loc[2025, "Total generation"] - mix.loc[2015, "Total generation"],
        "wind_solar_growth_TWh": changes.loc[["Wind", "Solar"], "change_TWh"].sum(),
        "wind_solar_contribution_pct": changes.loc[["Wind", "Solar"], "contribution_to_total_growth_pct"].sum(),
        "household_contribution_2022_24_pct": sector_change.loc["Mesken", "contribution_to_net_consumption_growth_pct"],
        "emissions_growth_pct": pct_change(emissions.iloc[0, 0], emissions.iloc[-1, 0]),
        "emissions_intensity_growth_pct": pct_change(emissions.iloc[0, 1], emissions.iloc[-1, 1]),
        "jan_oct_2026_demand_growth_pct": monthly.loc["Demand", "change_pct"],
        "jan_oct_2026_hydro_growth_pct": monthly.loc["Hydro", "change_pct"],
        "jan_oct_2026_gas_growth_pct": monthly.loc["Gas", "change_pct"],
        "jan_oct_renewables_share_change_pp": monthly_shares.loc[2026, "Renewables_share_pct"] - monthly_shares.loc[2025, "Renewables_share_pct"],
        "teias_ember_demand_gap_2025_TWh": t.loc[2025, "difference"],
        "teias_ember_generation_gap_2025_TWh": t.loc[2025, "difference_generation_TWh"],
        "teias_ember_solar_gap_2025_TWh": t.loc[2025, "difference_solar_TWh"],
        "ember_annual_demand_2025_TWh": g.loc[2025, "Demand"],
        "ember_monthly_sum_demand_2025_TWh": annual_monthly,
    }
    return {
        "annual": annual, "generation": g, "population_comparison": population,
        "sector_consumption": sectors, "sector_change": sector_change,
        "generation_mix": mix, "generation_changes": changes, "generation_shares": shares,
        "capacity": capacity, "emissions": emissions, "monthly_comparison": monthly,
        "monthly_demand": monthly_demand, "monthly_demand_yoy": yoy,
        "monthly_generation_shares": monthly_shares, "hydro_gas": hydro_gas,
        "hydro_gas_selected": hydro_gas.loc[[2019, 2021, 2025]].T,
        "teias_comparison": t, "teias_generation_comparison": teias_generation,
        "summary_metrics": pd.Series(metrics, name="value").rename_axis("metric").to_frame(),
        "input_versions": versions,
    }


def write_outputs(tables, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(out / f"{name}.csv", encoding="utf-8", index=True)


def run(raw, out):
    from visualizations import create_figures
    tables = calculate(load_inputs(raw))
    write_outputs(tables, out)
    create_figures(tables, out)
    print(tables["summary_metrics"].round(3).to_string())
    print(f"\n{len(tables)} CSV ve 13 PNG üretildi: {Path(out).resolve()}")
    return tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path, help="Ham dosyaların bulunduğu klasör")
    parser.add_argument("out", nargs="?", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    run(args.raw, args.out)
