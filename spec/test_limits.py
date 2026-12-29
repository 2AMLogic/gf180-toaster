"""Check the published target tables and budget arithmetic, in the units shown."""

import re
import sys
import unittest
from decimal import Decimal
from pathlib import Path


SPEC = Path(__file__).resolve().parent
sys.path.insert(0, str(SPEC))

from cold_start import hold_at_endpoint


def table_rows(path, first_column):
    lines = iter(path.read_text(encoding="utf-8").splitlines())
    for line in lines:
        if line.startswith(f"| {first_column} |"):
            break
    else:
        raise ValueError(f"Missing {first_column!r} table in {path}")
    next(lines)  # Markdown alignment row
    rows = []
    for line in lines:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


def volts(cell):
    return Decimal(cell.removesuffix(" V"))


def milliseconds(cell):
    return Decimal(cell.removeprefix("≤ ").removesuffix(" ms"))


class SpecificationLimits(unittest.TestCase):
    def test_readme_mirrors_target_fallback_and_stretch(self):
        spec = table_rows(SPEC / "README.md", "#")
        readme = table_rows(SPEC.parent / "README.md", "Parameter")
        self.assertEqual([row[1:5] for row in spec], readme)

    def test_clamp_caps_leave_room_for_uncertainty(self):
        profiles = table_rows(SPEC / "decisions/D-003-hold-down-driver.md", "Clamp profile")
        self.assertEqual({row[0] for row in profiles}, {"Low-drop", "Silicon"})
        for name, drop, cap, at_low, at_high in profiles:
            for vdd, published in [(Decimal("4.5"), at_low), (Decimal("5.5"), at_high)]:
                with self.subTest(clamp=name, vdd=vdd):
                    peak = min(vdd, volts(cap)) + volts(drop) + Decimal("0.15")
                    self.assertEqual(peak, volts(published))
                    self.assertLessEqual(peak + Decimal("0.10"), Decimal("5.95"))

    def test_cancel_qualification_and_release_budgets(self):
        profiles = table_rows(SPEC / "decisions/D-004-cancel-and-fault.md", "Profile")
        self.assertEqual([row[0] for row in profiles], ["Target", "Fallback", "Stretch"])
        cancel_row = next(row for row in table_rows(SPEC / "README.md", "#") if row[0] == "6")
        for row, spec_limit in zip(profiles, cancel_row[2:5]):
            profile, dwell, after_dwell, switch_off, winding, total = row
            with self.subTest(profile=profile):
                earliest, latest = map(Decimal, dwell.removesuffix(" ms").split("–"))
                self.assertEqual(earliest, Decimal("1" if profile == "Stretch" else "5"))
                self.assertGreater(latest, earliest)
                switch_limit = milliseconds(switch_off)
                self.assertEqual(switch_limit, Decimal("2" if profile == "Stretch" else "10"))
                self.assertLessEqual(latest + milliseconds(after_dwell), switch_limit)
                total_limit = milliseconds(total)
                self.assertLessEqual(switch_limit + milliseconds(winding), total_limit)
                self.assertEqual(total_limit, milliseconds(re.search(r"\d+ ms", spec_limit).group()))

    def test_cold_start_windows_end_at_the_shortest_hold_for_each_grade(self):
        comparison = SPEC / "decisions/D-007-comparison-basis.md"
        deadlines = table_rows(comparison, "Nominal maximum setting")
        self.assertEqual([row[0] for row in deadlines], ["240 s", "180 s"])
        accuracy_allowances = (Decimal("0.05"), Decimal("0.10"))
        for maximum, target, fallback in deadlines:
            nominal = Decimal(maximum.removesuffix(" s"))
            for allowance, published in zip(accuracy_allowances, (target, fallback)):
                with self.subTest(maximum=maximum, accuracy_allowance=allowance):
                    shortest_hold = nominal * Decimal("0.98") * (1 - allowance)
                    earliest, latest = map(Decimal, published.removesuffix(" s").split("–"))
                    self.assertEqual(latest, shortest_hold)
                    self.assertEqual(earliest, shortest_hold - Decimal("0.10"))

    def test_cold_start_hold_and_uncertainty_must_fit_the_endpoint_window(self):
        for endpoint in (Decimal("223.44"), Decimal("211.68")):
            with self.subTest(endpoint=endpoint):
                self.assertFalse(hold_at_endpoint(endpoint, Decimal("210.00"), Decimal("0.01")))
                # The two ends of the uncertainty interval just touch the window.
                midpoint = endpoint - Decimal("0.05")
                self.assertTrue(hold_at_endpoint(endpoint, midpoint, Decimal("0.05")))
                for offset in ("-0.01", "0.01"):
                    measured = midpoint + Decimal(offset)
                    self.assertFalse(hold_at_endpoint(endpoint, measured, Decimal("0.05")))

    def test_watchdog_release_and_normal_run_margins(self):
        decision = SPEC / "decisions/D-004-cancel-and-fault.md"
        clock = re.search(
            r"Use a (\d+) Hz nominal watchdog clock and a (\d+)-bit counter\.",
            decision.read_text(encoding="utf-8"),
        )
        self.assertIsNotNone(clock)
        frequency, counter_width = map(int, clock.groups())
        profiles = table_rows(decision, "Range and ceiling")
        self.assertEqual(len(profiles), 3)
        for profile, longest, count, nominal, window, release in profiles:
            with self.subTest(profile=profile):
                maximum, ceiling = map(Decimal, re.findall(r"\d+", profile))
                ticks = int(count.replace(",", ""))
                self.assertGreater(ticks, 0)
                self.assertLess(ticks, 2 ** counter_width)
                trip = Decimal(ticks) / frequency
                self.assertEqual(trip, Decimal(nominal.removesuffix(" s")))
                early, late = map(Decimal, window.removesuffix(" s").split("–"))
                physical = Decimal(release.removesuffix(" s"))
                self.assertEqual(early, trip * Decimal("0.95"))
                self.assertEqual(late, trip * Decimal("1.05"))
                self.assertEqual(physical, late + Decimal("0.10"))
                self.assertLessEqual(physical, ceiling)
                normal, fallback = map(Decimal, re.findall(r"\d+(?:\.\d+)?", longest))
                self.assertEqual(normal, maximum * Decimal("1.05"))
                self.assertEqual(fallback, maximum * Decimal("1.10"))
                self.assertGreaterEqual(early - fallback, Decimal("2"))


if __name__ == "__main__":
    unittest.main()
