"""Check the published target tables and budget arithmetic, in the units shown."""

import re
import unittest
from decimal import Decimal
from pathlib import Path


SPEC = Path(__file__).resolve().parent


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

    def test_terminal_drift_includes_both_temperature_coefficients(self):
        profiles = table_rows(SPEC / "decisions/D-001-timing-core.md", "Temperature")
        self.assertEqual([row[0] for row in profiles], ["85 °C", "−10 °C"])
        for row, delta in zip(profiles, (Decimal("60"), Decimal("-35"))):
            temperature, terminal_ratio, published_limit = row
            with self.subTest(temperature=temperature):
                terminal = 1 - Decimal("0.00792") * delta + Decimal("4.25e-5") * delta ** 2
                self.assertEqual(terminal, Decimal(terminal_ratio))

                tap = 1 - Decimal("870e-6") * delta
                film_corners = [
                    1 + coefficient * delta + Decimal("2.51e-6") * delta ** 2
                    for coefficient in (Decimal("-1200e-6"), Decimal("-800e-6"))
                ]
                # The terminals account for at most 0.20% of R at trim.
                worst_ratio_difference = max(abs(terminal - film) for film in film_corners)
                worst_percent = worst_ratio_difference * Decimal("0.20") / tap
                limit = Decimal(published_limit.removesuffix(" %"))
                self.assertLessEqual(worst_percent, limit)
                self.assertLessEqual(limit, Decimal("0.10"))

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
