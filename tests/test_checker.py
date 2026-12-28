"""Tests for ArtisanTrust."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_ARTISANS,
    TRADES,
    escrow_outline,
    get_artisan,
    normalise_trade,
    score_artisan,
    score_reasons,
    search_artisans,
    trust_band,
    trust_score,
)

HERE = Path(__file__).parent.parent

ALLOWED_AREAS = {"Keffi", "Abuja", "Lafia", "Makurdi"}


class TestTradeNormalisation(unittest.TestCase):
    def test_canonical_trades_accepted(self):
        for key in TRADES:
            self.assertEqual(normalise_trade(key), key)

    def test_aliases_accepted(self):
        self.assertEqual(normalise_trade("Plumbing"), "plumber")
        self.assertEqual(normalise_trade("electrical"), "electrician")
        self.assertEqual(normalise_trade("Carpentry"), "carpenter")
        self.assertEqual(normalise_trade("painting"), "painter")
        self.assertEqual(normalise_trade("Welding"), "welder")
        self.assertEqual(normalise_trade("tiling"), "tiler")

    def test_invalid_trade_raises(self):
        for bad in ("", "mason", "roofer", "VIP", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    normalise_trade(bad)


class TestDemoData(unittest.TestCase):
    def test_demo_list_has_twelve_artisans(self):
        self.assertEqual(len(DEMO_ARTISANS), 12)

    def test_every_demo_artisan_is_labelled_demo(self):
        for artisan in DEMO_ARTISANS:
            with self.subTest(name=artisan.name):
                self.assertIn("(DEMO)", artisan.name)

    def test_demo_areas_are_plausible_nigerian_towns(self):
        for artisan in DEMO_ARTISANS:
            with self.subTest(name=artisan.name):
                self.assertIn(artisan.area, ALLOWED_AREAS)

    def test_demo_trades_are_all_known(self):
        for artisan in DEMO_ARTISANS:
            with self.subTest(name=artisan.name):
                self.assertIn(artisan.trade, TRADES)

    def test_demo_figures_are_non_negative(self):
        for artisan in DEMO_ARTISANS:
            for field in ("completed_jobs", "verified_reviews",
                          "complaints", "years_active",
                          "hourly_rate_ngn"):
                self.assertGreaterEqual(getattr(artisan, field), 0)
            self.assertGreaterEqual(artisan.on_time_rate, 0)
            self.assertLessEqual(artisan.on_time_rate, 100)
            self.assertGreaterEqual(artisan.avg_rating, 0)
            self.assertLessEqual(artisan.avg_rating, 5)

    def test_demo_data_covers_several_trades_and_areas(self):
        trades = {a.trade for a in DEMO_ARTISANS}
        areas = {a.area for a in DEMO_ARTISANS}
        self.assertGreaterEqual(len(trades), 5)
        self.assertGreaterEqual(len(areas), 3)

    def test_demo_scores_have_a_spread_including_avoid(self):
        bands = {trust_band(trust_score(a)) for a in DEMO_ARTISANS}
        self.assertIn("TRUSTED", bands)
        self.assertIn("RELIABLE", bands)
        self.assertIn("CAUTION", bands)
        self.assertIn("AVOID", bands)


class TestTrustScore(unittest.TestCase):
    def test_score_formula_top_artisan(self):
        # Emeka (DEMO): 96% on-time, 46 reviews, 87 jobs, 9 years,
        # ID verified, 0 complaints:
        # 38.4 + 18.4 + 13.05 + 9 + 10 - 0 = 88.85 -> 89
        self.assertEqual(trust_score(DEMO_ARTISANS[0]), 89)

    def test_score_formula_worst_artisan(self):
        # Peter (DEMO): 68% on-time, 9 reviews, 25 jobs, 2 years,
        # ID not verified, 3 complaints:
        # 27.2 + 3.6 + 3.75 + 2 + 0 - 24 = 12.55 -> 13
        self.assertEqual(trust_score(DEMO_ARTISANS[7]), 13)

    def test_scores_are_within_zero_to_one_hundred(self):
        for artisan in DEMO_ARTISANS:
            with self.subTest(name=artisan.name):
                score = trust_score(artisan)
                self.assertGreaterEqual(score, 0)
                self.assertLessEqual(score, 100)

    def test_complaints_pull_the_score_down(self):
        good = DEMO_ARTISANS[0]  # 0 complaints, score 89
        self.assertEqual(trust_score(good), 89)
        # Same artisan with 3 complaints loses 24 points.
        from dataclasses import replace
        complained = replace(good, complaints=3)
        self.assertEqual(trust_score(complained), 65)

    def test_id_verified_adds_ten_points(self):
        from dataclasses import replace
        artisan = DEMO_ARTISANS[4]  # Ibrahim, ID not verified, 38
        self.assertEqual(trust_score(artisan), 38)
        verified = replace(artisan, id_verified=True)
        self.assertEqual(trust_score(verified), 48)


class TestTrustBand(unittest.TestCase):
    def test_band_boundaries(self):
        self.assertEqual(trust_band(100), "TRUSTED")
        self.assertEqual(trust_band(80), "TRUSTED")
        self.assertEqual(trust_band(79), "RELIABLE")
        self.assertEqual(trust_band(60), "RELIABLE")
        self.assertEqual(trust_band(59), "CAUTION")
        self.assertEqual(trust_band(40), "CAUTION")
        self.assertEqual(trust_band(39), "AVOID")
        self.assertEqual(trust_band(0), "AVOID")


class TestScoreReasons(unittest.TestCase):
    def test_reasons_cover_every_component(self):
        reasons = score_reasons(DEMO_ARTISANS[0])
        joined = " ".join(reasons)
        self.assertIn("On-time rate 96%", joined)
        self.assertIn("46 verified review(s)", joined)
        self.assertIn("87 completed job(s)", joined)
        self.assertIn("9 year(s) active", joined)
        self.assertIn("ID verified", joined)
        self.assertIn("No complaints", joined)
        self.assertEqual(len(reasons), 6)

    def test_reasons_flag_unverified_id_and_complaints(self):
        reasons = score_reasons(DEMO_ARTISANS[7])  # Peter, AVOID
        joined = " ".join(reasons)
        self.assertIn("ID not verified", joined)
        self.assertIn("3 complaint(s) recorded (-24)", joined)


class TestSearchFilters(unittest.TestCase):
    def test_example_search_plumber_in_keffi(self):
        result = search_artisans("plumber", "Keffi")
        names = [r.artisan.name for r in result.results]
        self.assertEqual(names, ["Emeka Okonkwo (DEMO)"])
        self.assertEqual(result.results[0].score, 89)
        self.assertEqual(result.results[0].band, "TRUSTED")
        self.assertEqual(result.excluded_other_trade, 10)
        self.assertEqual(result.excluded_other_area, 1)

    def test_trade_filter_only(self):
        result = search_artisans("electrician")
        names = [r.artisan.name for r in result.results]
        self.assertEqual(names, [
            "Amina Bello (DEMO)",
            "Peter Okafor (DEMO)",
        ])

    def test_area_filter_is_case_insensitive_substring(self):
        result = search_artisans(area="abu")
        self.assertEqual(result.total, 5)
        self.assertTrue(all(r.artisan.area == "Abuja"
                            for r in result.results))

    def test_no_filters_returns_all_ranked_by_score(self):
        result = search_artisans()
        self.assertEqual(result.total, 12)
        scores = [r.score for r in result.results]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(result.results[0].artisan.name,
                         "Emeka Okonkwo (DEMO)")
        self.assertEqual(result.results[-1].artisan.name,
                         "Peter Okafor (DEMO)")

    def test_no_match_returns_empty_with_advice(self):
        result = search_artisans("welder", "Makurdi")
        self.assertEqual(result.results, [])
        self.assertEqual(result.total, 0)
        self.assertTrue(any("No DEMO artisan matches" in a
                            for a in result.advice))

    def test_invalid_trade_raises(self):
        with self.assertRaises(ValueError):
            search_artisans("mason")

    def test_trade_alias_accepted_in_search(self):
        result = search_artisans("plumbing", "Keffi")
        self.assertEqual(result.total, 1)
        self.assertEqual(result.trade, "plumber")

    def test_avoid_band_artisans_are_included_not_hidden(self):
        result = search_artisans()
        avoid = [r for r in result.results if r.band == "AVOID"]
        self.assertGreaterEqual(len(avoid), 1)
        self.assertIn("Peter Okafor (DEMO)",
                      [r.artisan.name for r in avoid])


class TestGetArtisan(unittest.TestCase):
    def test_found_by_name_fragment(self):
        artisan = get_artisan("Emeka")
        self.assertEqual(artisan.name, "Emeka Okonkwo (DEMO)")

    def test_case_insensitive(self):
        artisan = get_artisan("amina bello")
        self.assertEqual(artisan.name, "Amina Bello (DEMO)")

    def test_unknown_name_raises(self):
        with self.assertRaises(ValueError):
            get_artisan("Nobody Here")

    def test_ambiguous_name_raises(self):
        with self.assertRaises(ValueError):
            get_artisan("Ade")  # Blessing Ade and Samuel Adewale


class TestEscrowOutline(unittest.TestCase):
    def test_outline_has_five_steps(self):
        outline = escrow_outline(50000)
        self.assertEqual(outline["job_amount_ngn"], 50000)
        self.assertEqual(outline["dispute_window_hours"], 48)
        self.assertTrue(outline["demo"])
        self.assertEqual(len(outline["steps"]), 5)
        titles = [s["title"] for s in outline["steps"]]
        self.assertEqual(titles, [
            "Agree the job and the price",
            "Customer pays into escrow",
            "Artisan does the work",
            "Customer inspects and confirms",
            "Escrow releases the payment",
        ])

    def test_outline_states_it_is_an_outline_only(self):
        outline = escrow_outline(25000)
        joined = " ".join(outline["notes"])
        self.assertIn("OUTLINE ONLY", joined)
        self.assertIn("no real money moves", joined)

    def test_invalid_amount_raises(self):
        for bad in (0, -100, "abc", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    escrow_outline(bad)


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Emeka Okonkwo (DEMO)", result.stdout)
        self.assertIn("TRUSTED", result.stdout)
        self.assertIn("89/100", result.stdout)
        self.assertIn("DEMO data", result.stdout)

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(data["demo"])
        self.assertEqual(data["trade"], "plumber")
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["results"][0]["trust_score"], 89)
        self.assertTrue(all(r["demo"] for r in data["results"]))

    def test_cli_direct_flags_run(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--trade", "electrician", "--area", "Abuja"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Amina Bello (DEMO)", result.stdout)
        self.assertIn("TRUSTED", result.stdout)

    def test_cli_detail_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--detail", "Peter"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Peter Okafor (DEMO)", result.stdout)
        self.assertIn("AVOID", result.stdout)
        self.assertIn("13/100", result.stdout)

    def test_cli_escrow_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--escrow", "50000"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Escrow payment flow", result.stdout)
        self.assertIn("₦50,000", result.stdout)
        self.assertIn("OUTLINE ONLY", result.stdout)

    def test_cli_invalid_trade_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--trade", "mason"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
