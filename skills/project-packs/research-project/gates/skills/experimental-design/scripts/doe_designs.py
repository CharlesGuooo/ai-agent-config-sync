"""Two design matrices for ML experiments, standard library only.

  latin_hypercube       space-filling sample of continuous ranges: a hyperparameter sweep
  fractional_factorial  2^(k-p) two-level screen: which of k switches matter, in 2^(k-p) runs
  write_csv             save a design so the run plan can cite the file

A design is a list of dicts, one per run, keyed by factor name in the order given. With
randomize=True a 1-based "run_order" key comes first and the rows are returned in that order.
A seed reproduces a design under the same Python version; record both beside the CSV.

Examples:
  latin_hypercube({"log10_lr": (-5, -3), "warmup_frac": (0.0, 0.1)}, 16, seed=7)
  fractional_factorial({"A": (False, True), "B": (False, True), "C": (False, True),
                        "D": (False, True)}, "a b c abc")
"""

import csv
import itertools
import math
import random

RUN_ORDER = "run_order"


def _names(factors):
    if not factors or RUN_ORDER in factors:
        raise ValueError(f"provide at least one factor; {RUN_ORDER!r} is reserved")
    return list(factors)


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _positive_int(value, what):
    if not (_is_number(value) and math.isfinite(value) and value == int(value) and value >= 1):
        raise ValueError(f"{what} must be a positive integer")
    return int(value)


def _ranges(factors):
    names = _names(factors)
    for name in names:
        levels = factors[name]
        ok = (isinstance(levels, (tuple, list)) and len(levels) == 2
              and all(_is_number(v) and math.isfinite(v) for v in levels)
              and levels[0] < levels[1])
        if not ok:
            raise ValueError(f"{name!r} needs a range of two finite numbers, low < high")
    return names


def _with_run_order(rows, rng):
    rows = list(rows)
    rng.shuffle(rows)
    return [{RUN_ORDER: i, **row} for i, row in enumerate(rows, start=1)]


def _unit_hypercube(rng, n, d):
    """One Latin hypercube in [0, 1)^d: each column visits each of n equal bins exactly once."""
    columns = []
    for _ in range(d):
        bins = list(range(n))
        rng.shuffle(bins)
        columns.append([(b + rng.random()) / n for b in bins])
    return [list(point) for point in zip(*columns)]


def _min_distance(points):
    if len(points) < 2:
        return math.inf
    return min(math.dist(a, b) for a, b in itertools.combinations(points, 2))


def latin_hypercube(factors, n_samples, criterion="maximin", seed=0, randomize=False, iterations=20):
    """Space-filling sample of continuous ranges: factors maps name -> (low, high).

    Each range is cut into n_samples equal bins and every bin is sampled exactly once, so a
    sweep of 16 runs still covers each hyperparameter's whole range. A log-scale
    hyperparameter is given as its exponent ({"log10_lr": (-5, -3)}) and exponentiated by the
    caller. Round an integer hyperparameter after sampling, or screen it as a level instead.

    criterion="maximin" keeps, of `iterations` random hypercubes, the one whose closest two
    points (in the unit cube) are farthest apart; None keeps the first. Maximin compares every
    pair of points, so for a few hundred samples or more pass criterion=None.
    """
    names = _ranges(factors)
    n = _positive_int(n_samples, "n_samples")
    if criterion not in ("maximin", None):
        raise ValueError("criterion must be 'maximin' or None")
    tries = _positive_int(iterations, "iterations") if criterion == "maximin" else 1

    rng = random.Random(seed)
    candidates = [_unit_hypercube(rng, n, len(names)) for _ in range(tries)]
    best = max(candidates, key=_min_distance)  # max() keeps the first of equals
    rows = [{name: factors[name][0] + u * (factors[name][1] - factors[name][0])
             for name, u in zip(names, point)} for point in best]
    return _with_run_order(rows, rng) if randomize else rows


def _parse_generator(generator, count):
    """Columns of signs from Yates notation: "a b c abc" is A, B, C and D = ABC.

    Single letters are the base factors, a full factorial in 2^len(base) runs; a longer word is
    the product of its base columns; a leading "-" negates a word.
    """
    words = generator.split() if isinstance(generator, str) else []
    if not words:
        raise ValueError("generator must name at least one factor, e.g. 'a b c abc'")
    if len(words) != count:
        raise ValueError(f"generator defines {len(words)} factors but {count} were named")
    parsed = []
    for word in words:
        sign, letters = (-1, word[1:]) if word.startswith("-") else (1, word)
        if not letters or not all("a" <= ch <= "z" for ch in letters):
            raise ValueError(f"generator word {word!r} must be lowercase letters, optionally after '-'")
        if len(set(letters)) != len(letters):
            raise ValueError(f"generator word {word!r} repeats a letter")
        if len(letters) == 1 and sign < 0:
            raise ValueError(f"generator word {word!r}: a single letter is a base factor and takes no sign")
        parsed.append((sign, letters))
    base = [letters for sign, letters in parsed if len(letters) == 1]
    if not base:
        raise ValueError("generator needs at least one single base letter, e.g. 'a b ab'")
    seen = set()
    for sign, letters in parsed:
        key = frozenset(letters)
        if key in seen:
            raise ValueError(f"generator names the column {letters!r} twice; the design would be degenerate")
        seen.add(key)
        missing = [ch for ch in letters if ch not in base]
        if missing:
            raise ValueError(f"generator word {letters!r} uses {''.join(missing)!r}, which is not a base letter")
    return parsed, base


def fractional_factorial(factors, generator, randomize=True, seed=0):
    """2^(k-p) fractional factorial: factors maps name -> (level at -1, level at +1).

    Levels may be numbers, switches (False, True) or names ("pre", "post"). The generator's
    words map to the factors in order. "a b c abc" puts 4 factors in 8 runs with D aliased to
    ABC (defining relation I = ABCD, resolution IV): main effects are clear of two-factor
    interactions, which are aliased in pairs (AB with CD). Read the aliasing before reading
    "no effect" into a column. The base factors run in standard order, the first alternating
    fastest.
    """
    names = _names(factors)
    for name in names:
        levels = factors[name]
        ok = (isinstance(levels, (tuple, list)) and len(levels) == 2 and levels[0] != levels[1]
              and not any(isinstance(v, float) and not math.isfinite(v) for v in levels))
        if not ok:
            raise ValueError(f"{name!r} needs two distinct, finite levels as a (low, high) pair")
    parsed, base = _parse_generator(generator, len(names))

    rows = []
    for i in range(2 ** len(base)):
        coded = {letter: 1 if (i >> j) & 1 else -1 for j, letter in enumerate(base)}
        row = {}
        for name, (sign, letters) in zip(names, parsed):
            value = sign * math.prod(coded[ch] for ch in letters)
            row[name] = factors[name][0] if value < 0 else factors[name][1]
        rows.append(row)
    return _with_run_order(rows, random.Random(seed)) if randomize else rows


def write_csv(rows, path):
    """Write a design to CSV with a header row, in the column order of the first row."""
    if not rows:
        raise ValueError("the design has no rows to write")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
