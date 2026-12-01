"""Offline tests for doe_designs.py (stdlib only).

Run from the skill directory:  python scripts/tests/check_doe_designs.py -v
Named check_*.py, not test_*.py, so a pytest run in a project that links this skill never
collects and executes it as a side effect.
"""

import csv
import itertools
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))

import doe_designs as doe  # noqa: E402


def _min_distance(rows, factors):
    """Smallest pairwise distance between rows, measured in the unit cube."""
    names = list(factors)
    unit = [[(r[n] - factors[n][0]) / (factors[n][1] - factors[n][0]) for n in names] for r in rows]
    return min(math.dist(a, b) for a, b in itertools.combinations(unit, 2))


class LatinHypercubeTests(unittest.TestCase):
    FACTORS = {"log10_lr": (-5.0, -3.0), "warmup_frac": (0.0, 0.1)}

    def test_each_interval_is_used_exactly_once(self):
        for criterion in (None, "maximin"):
            with self.subTest(criterion=criterion):
                rows = doe.latin_hypercube({"x": (0, 1), "y": (0, 1)}, 12, criterion=criterion, seed=8)
                self.assertEqual(len(rows), 12)
                for name in ("x", "y"):
                    bins = sorted(min(int(12 * r[name]), 11) for r in rows)
                    self.assertEqual(bins, list(range(12)))

    def test_values_stay_inside_every_range(self):
        rows = doe.latin_hypercube({"x": (2.0, 5.0), "y": (-1.0, 1.0)}, 20, seed=3)
        for r in rows:
            self.assertTrue(2.0 <= r["x"] <= 5.0)
            self.assertTrue(-1.0 <= r["y"] <= 1.0)

    def test_the_same_seed_reproduces_the_design(self):
        self.assertEqual(doe.latin_hypercube(self.FACTORS, 15, seed=9),
                         doe.latin_hypercube(self.FACTORS, 15, seed=9))

    def test_different_seeds_give_different_designs(self):
        self.assertNotEqual(doe.latin_hypercube(self.FACTORS, 15, seed=1),
                            doe.latin_hypercube(self.FACTORS, 15, seed=2))

    def test_maximin_spreads_points_at_least_as_well_as_one_plain_draw(self):
        # maximin keeps the best of `iterations` hypercubes; its first candidate is the plain draw.
        plain = doe.latin_hypercube(self.FACTORS, 10, criterion=None, seed=4)
        spread = doe.latin_hypercube(self.FACTORS, 10, criterion="maximin", seed=4, iterations=30)
        self.assertGreaterEqual(_min_distance(spread, self.FACTORS), _min_distance(plain, self.FACTORS))

    def test_columns_come_back_in_the_order_given(self):
        rows = doe.latin_hypercube({"b": (0, 1), "a": (0, 1)}, 3, seed=0)
        self.assertEqual(list(rows[0]), ["b", "a"])

    def test_randomize_adds_a_run_order_column_first(self):
        rows = doe.latin_hypercube(self.FACTORS, 6, seed=5, randomize=True)
        self.assertEqual(list(rows[0])[0], "run_order")
        self.assertEqual([r["run_order"] for r in rows], [1, 2, 3, 4, 5, 6])

    def test_invalid_ranges_are_refused(self):
        for levels in [(1, 1), (5, 2), (1, 2, 3), (0, math.inf), (math.nan, 1), ("a", "b"), (False, True)]:
            with self.subTest(levels=levels):
                with self.assertRaisesRegex(ValueError, "two finite numbers"):
                    doe.latin_hypercube({"x": levels}, 4)

    def test_sample_count_must_be_a_positive_integer(self):
        for n in (0, -1, 2.5, True, "4", math.inf, math.nan):
            with self.subTest(n=n):
                with self.assertRaisesRegex(ValueError, "n_samples"):
                    doe.latin_hypercube({"x": (0, 1)}, n)
        for iterations in (0, 1.5, math.inf):
            with self.subTest(iterations=iterations):
                with self.assertRaisesRegex(ValueError, "iterations"):
                    doe.latin_hypercube({"x": (0, 1)}, 4, iterations=iterations)

    def test_unknown_criterion_is_refused(self):
        with self.assertRaisesRegex(ValueError, "criterion"):
            doe.latin_hypercube({"x": (0, 1)}, 4, criterion="correlation")

    def test_empty_factors_and_the_reserved_name_are_refused(self):
        for factors in ({}, {"run_order": (0, 1)}):
            with self.subTest(factors=factors):
                with self.assertRaisesRegex(ValueError, "factor"):
                    doe.latin_hypercube(factors, 4)


class FractionalFactorialTests(unittest.TestCase):
    ABCD = {name: (-1, 1) for name in "ABCD"}

    def test_a_half_fraction_has_eight_runs_and_aliases_ab_with_cd(self):
        rows = doe.fractional_factorial(self.ABCD, "a b c abc", randomize=False)
        self.assertEqual(len(rows), 8)  # 2^(4-1), not 2^4
        for r in rows:
            self.assertEqual(r["A"] * r["B"], r["C"] * r["D"])  # I = ABCD: two-factor interactions alias in pairs

    def test_columns_are_balanced_and_orthogonal(self):
        rows = doe.fractional_factorial(self.ABCD, "a b c abc", randomize=False)
        for name in self.ABCD:
            self.assertEqual(sum(r[name] for r in rows), 0)
        for x, y in itertools.combinations(self.ABCD, 2):
            self.assertEqual(sum(r[x] * r[y] for r in rows), 0)

    def test_the_base_factors_form_a_full_factorial(self):
        rows = doe.fractional_factorial(self.ABCD, "a b c abc", randomize=False)
        self.assertEqual(len({(r["A"], r["B"], r["C"]) for r in rows}), 8)

    def test_the_first_base_factor_alternates_fastest(self):
        rows = doe.fractional_factorial({"A": (-1, 1), "B": (-1, 1)}, "a b", randomize=False)
        self.assertEqual([(r["A"], r["B"]) for r in rows], [(-1, -1), (1, -1), (-1, 1), (1, 1)])

    def test_a_negated_generator_flips_its_column(self):
        plus = doe.fractional_factorial(self.ABCD, "a b c abc", randomize=False)
        minus = doe.fractional_factorial(self.ABCD, "a b c -abc", randomize=False)
        self.assertEqual([r["D"] for r in minus], [-r["D"] for r in plus])

    def test_levels_decode_to_what_was_given_including_switches_and_names(self):
        factors = {"lr": (1e-4, 3e-4), "warmup": (False, True), "norm": ("pre", "post")}
        rows = doe.fractional_factorial(factors, "a b ab", randomize=False)
        self.assertEqual(len(rows), 4)
        self.assertEqual({r["lr"] for r in rows}, {1e-4, 3e-4})
        self.assertEqual({r["warmup"] for r in rows}, {False, True})
        self.assertEqual({r["norm"] for r in rows}, {"pre", "post"})
        self.assertEqual(rows[0], {"lr": 1e-4, "warmup": False, "norm": "post"})  # -1,-1 -> ab = +1

    def test_a_generator_naming_the_wrong_factor_count_is_refused(self):
        with self.assertRaisesRegex(ValueError, "generator defines 3 factors"):
            doe.fractional_factorial({"a": (0, 1), "b": (0, 1)}, "a b c")

    def test_malformed_generators_are_refused(self):
        # One factor per token, so the count always matches and only the malformation can fail.
        cases = {
            "a b ad": "base letter",        # d is not a base factor
            "a a ab": "twice",              # a base factor repeated
            "a b aab": "repeats",           # a letter repeated inside one word
            "a b A": "lowercase",
            "a b ab ba": "twice",           # ab and ba are the same column
            "a b -a": "single letter",      # a signed main effect is a copy of a
            "ab bc ac": "base letter",      # no base factors at all
            "a b a+b": "lowercase",
        }
        for generator, message in cases.items():
            with self.subTest(generator=generator):
                factors = {f"f{i}": (0, 1) for i in range(len(generator.split()))}
                with self.assertRaisesRegex(ValueError, message):
                    doe.fractional_factorial(factors, generator)

    def test_an_empty_generator_is_refused(self):
        with self.assertRaisesRegex(ValueError, "generator"):
            doe.fractional_factorial({"x": (0, 1)}, "  ")

    def test_each_factor_needs_two_distinct_finite_levels(self):
        for levels in [(1, 1), (1, 2, 3), (0, math.inf), (math.nan, 1), "ab"]:
            with self.subTest(levels=levels):
                with self.assertRaisesRegex(ValueError, "two distinct"):
                    doe.fractional_factorial({"x": levels, "y": (0, 1)}, "a b")

    def test_randomize_is_a_seeded_permutation_with_run_order_first(self):
        canonical = doe.fractional_factorial(self.ABCD, "a b c abc", randomize=False)
        shuffled = doe.fractional_factorial(self.ABCD, "a b c abc", randomize=True, seed=4)
        self.assertEqual(list(shuffled[0])[0], "run_order")
        self.assertEqual([r["run_order"] for r in shuffled], list(range(1, 9)))
        strip = lambda rows: sorted(tuple(r[n] for n in self.ABCD) for r in rows)  # noqa: E731
        self.assertEqual(strip(shuffled), strip(canonical))
        self.assertEqual(shuffled, doe.fractional_factorial(self.ABCD, "a b c abc", randomize=True, seed=4))


class WriteCsvTests(unittest.TestCase):
    def test_rows_round_trip_with_a_header(self):
        rows = doe.fractional_factorial({"A": (0, 1), "B": (0, 1)}, "a b", randomize=False)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "design.csv")
            doe.write_csv(rows, path)
            with open(path, newline="", encoding="utf-8") as f:
                back = list(csv.DictReader(f))
        self.assertEqual([list(r) for r in back][0], ["A", "B"])
        self.assertEqual([(int(r["A"]), int(r["B"])) for r in back], [(r["A"], r["B"]) for r in rows])

    def test_an_empty_design_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no rows"):
            doe.write_csv([], "unused.csv")


if __name__ == "__main__":
    unittest.main()
