"""Rapor arşivine ait yayımlanan sayıların ve hesapların kontrolü.

Önce analysis.py çalıştırılırsa yeni üretilen çıktılar da bu testlerle sınanır.
Farklı bir veri revizyonunda raporun eski referans değerleriyle eşleşme beklenmez.
"""
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "outputs"


def read(name):
    return pd.read_csv(OUT / (name + ".csv"), index_col=0)


class ReportTests(unittest.TestCase):
    def test_report_metrics(self):
        metrics = read("summary_metrics")["value"]
        expected = {
            "turkey_demand_growth_pct": 32.4, "world_demand_growth_pct": 32.7,
            "population_growth_pct": 9.3, "per_capita_growth_pct": 21.1,
            "wind_solar_share_2025_pct": 21.7, "fossil_share_2015_pct": 68.0,
            "fossil_share_2025_pct": 56.7, "total_generation_growth_TWh": 92.1,
            "wind_solar_growth_TWh": 64.8, "wind_solar_contribution_pct": 70.4,
            "household_contribution_2022_24_pct": 59.2,
            "emissions_growth_pct": 27.4, "emissions_intensity_growth_pct": -5.8,
            "jan_oct_2026_demand_growth_pct": 1.5, "jan_oct_2026_hydro_growth_pct": 81.3,
            "jan_oct_2026_gas_growth_pct": -46.4, "jan_oct_renewables_share_change_pp": 14.8,
            "teias_ember_demand_gap_2025_TWh": 13.0, "teias_ember_generation_gap_2025_TWh": 13.1,
            "teias_ember_solar_gap_2025_TWh": 6.3,
        }
        for name, val in expected.items():
            with self.subTest(metric=name):
                self.assertAlmostEqual(metrics.loc[name], val, delta=0.051)

    def test_annual_and_population(self):
        a = read("annual")
        self.assertEqual(list(a.index), list(range(2015, 2026)))
        self.assertAlmostEqual(a.loc[2015, "Turkey_TWh"], 265.71, places=2)
        self.assertAlmostEqual(a.loc[2025, "Turkey_TWh"], 351.80, places=2)
        self.assertEqual(a.loc[2015, "Turkey_index"], 100)
        self.assertEqual(a.loc[2015, "World_index"], 100)
        np.testing.assert_allclose(a["kWh_per_person"], a.Turkey_TWh * 1e9 / a.Population)
        self.assertAlmostEqual(a.loc[2021, "Turkey_yoy_pct"], 8.2, delta=.051)

    def test_sector_values(self):
        s = read("sector_consumption")
        self.assertAlmostEqual(s.loc[2024, "net_consumption_TWh"], 308.6739)
        self.assertAlmostEqual(s.loc[2024, "Sanayi_approx_TWh"], 134.0, delta=.051)
        self.assertAlmostEqual(s.loc[2024, "Mesken_approx_TWh"], 74.7, delta=.051)
        for sector in ["Sanayi", "Ticaret ve kamu", "Mesken", "Tarım", "Aydınlatma"]:
            np.testing.assert_allclose(s[f"{sector}_approx_TWh"], s.net_consumption_TWh * s[f"{sector}_share_pct"] / 100)

    def test_mix_and_capacity(self):
        mix = read("generation_mix")
        np.testing.assert_allclose(mix.drop(columns="Total generation").sum(axis=1), mix["Total generation"])
        change = read("generation_changes")
        self.assertAlmostEqual(change.change_TWh.sum(), 92.09, places=2)
        self.assertAlmostEqual(change.contribution_to_total_growth_pct.sum(), 100)
        cap = read("capacity")
        for year, solar, wind in [(2015, .25, 4.50), (2020, 6.67, 8.83), (2025, 25.47, 14.78)]:
            self.assertAlmostEqual(cap.loc[year, "Solar"], solar)
            self.assertAlmostEqual(cap.loc[year, "Wind"], wind)

    def test_emissions(self):
        em = read("emissions")
        self.assertAlmostEqual(em.loc[2015, "Emissions (MtCO2e)"], 132.2, delta=.051)
        self.assertAlmostEqual(em.loc[2025, "Emissions (MtCO2e)"], 168.4, delta=.051)
        self.assertAlmostEqual(em.loc[2025, "Emissions intensity (gCO2e/kWh)"], 475.8, delta=.051)

    def test_equal_months_and_yoy(self):
        m = read("monthly_demand")
        self.assertEqual(list(m.index), list(range(1, 11)))
        np.testing.assert_allclose(m["change_pct"], (m["2026"] / m["2025"] - 1) * 100)
        totals = read("monthly_comparison")
        self.assertAlmostEqual(m["2025"].sum(), totals.loc["Demand", "2025"])
        self.assertAlmostEqual(m["2026"].sum(), totals.loc["Demand", "2026"])
        hist = read("monthly_demand_yoy")
        self.assertAlmostEqual(hist.loc["2020-04-01", "yoy_pct"], -14.0, delta=.051)
        self.assertAlmostEqual(hist.loc["2020-05-01", "yoy_pct"], -15.6, delta=.051)

    def test_teias(self):
        t = read("teias_comparison")
        np.testing.assert_allclose(t.difference, t.TEIAS_demand - t.Ember_demand)
        self.assertEqual(list(t.index), list(range(2019, 2026)))
        self.assertTrue(t.loc[2019:2024, "TEIAS_solar"].isna().all())
        self.assertAlmostEqual(t.loc[2025, "TEIAS_solar"], 43.52, delta=.006)
        self.assertAlmostEqual(t.loc[2025, "Ember_solar"], 37.25)

    def test_output_completeness(self):
        self.assertTrue(read("input_versions").matches_report_archive.all())
        names = ["summary", "demand_absolute", "demand", "population_comparison",
                 "sector_consumption", "generation", "generation_changes", "capacity",
                 "emissions", "monthly_demand", "monthly_sources", "hydro_gas", "teias_gap"]
        for name in names:
            with self.subTest(figure=name):
                p = OUT / (name + ".png")
                self.assertTrue(p.is_file() and p.stat().st_size > 1000)


if __name__ == "__main__":
    unittest.main()
