"""Paired three-way football probability evaluation. Requires Python 3.10+."""
import argparse
import csv
import json
import math
import sys
from datetime import date
from pathlib import Path


OUTCOMES = ("H", "D", "A")
REQUIRED = {"date", "home", "away", "result"} | {
    f"{prefix}_{side}" for prefix in ("odds", "model") for side in OUTCOMES
}


def vector(row, prefix, *, odds=False):
    values = [float(row[f"{prefix}_{side}"]) for side in OUTCOMES]
    if not all(math.isfinite(x) for x in values):
        raise ValueError(f"{prefix}: expected finite numbers")
    if odds:
        if min(values) <= 1:
            raise ValueError("decimal odds must exceed 1")
        values = [1 / x for x in values]
    elif min(values) <= 0 or max(values) >= 1 or abs(sum(values) - 1) > 0.0001:
        raise ValueError(f"{prefix}: probabilities must be positive and sum to 1")
    return [x / sum(values) for x in values]


class Metrics:
    def __init__(self):
        self.n = 0
        self.log_loss = self.brier = self.top_hit = 0.0

    def add(self, probs, actual):
        self.n += 1
        self.log_loss -= math.log(probs[actual])
        self.brier += sum((p - (i == actual)) ** 2 for i, p in enumerate(probs))
        top = [i for i, p in enumerate(probs) if p == max(probs)]
        self.top_hit += (actual in top) / len(top)

    def means(self):
        return {k: getattr(self, k) / self.n for k in ("log_loss", "brier", "top_hit")}


class Paired:
    def __init__(self):
        self.reference = Metrics()
        self.model = Metrics()
        self.change = [0.0] * 3

    def add(self, reference, model, actual):
        self.reference.add(reference, actual)
        self.model.add(model, actual)
        for i in range(3):
            self.change[i] += abs(model[i] - reference[i])

    def result(self):
        if not self.model.n:
            return {"n": 0}
        reference, model = self.reference.means(), self.model.means()
        return {"n": self.model.n, "reference": reference, "model": model,
                "mean_abs_change_pp": {side: 100 * value / self.model.n
                                       for side, value in zip(OUTCOMES, self.change)},
                "delta": {k: model[k] - reference[k] for k in model}}


def evaluate(path, since=None, until=None):
    if since and until and since >= until:
        raise ValueError("--since must precede --until")
    market, seen = Paired(), set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or REQUIRED.difference(fields):
            raise ValueError("missing required columns or repeated header; see README")
        prefixes = sorted({f.rsplit("_", 1)[0] for f in fields if f.startswith("without_")})
        for prefix in prefixes:
            if not prefix[8:] or any(f"{prefix}_{s}" not in fields for s in OUTCOMES):
                raise ValueError(f"incomplete module columns: {prefix}")
        modules = {prefix: Paired() for prefix in prefixes}
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("row width differs from header")
                day = date.fromisoformat(row["date"].strip())
                if (since and day < since) or (until and day >= until):
                    continue
                key = (day, row["home"].strip().casefold(), row["away"].strip().casefold())
                if not all(key) or key[1] == key[2] or key in seen:
                    raise ValueError(f"empty, identical or duplicate teams: {key}")
                seen.add(key)
                actual = OUTCOMES.index(row["result"].strip().upper())
                model = vector(row, "model")
                market.add(vector(row, "odds", odds=True), model, actual)
                for prefix, pair in modules.items():
                    if any(row[f"{prefix}_{s}"].strip() for s in OUTCOMES):
                        pair.add(vector(row, prefix), model, actual)
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from error
    if not seen:
        raise ValueError("no fixtures in the requested period")
    return {"market_comparison": market.result(),
            "module_comparisons": {p[8:]: v.result() for p, v in modules.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--since", type=date.fromisoformat, help="inclusive YYYY-MM-DD")
    parser.add_argument("--until", type=date.fromisoformat, help="exclusive YYYY-MM-DD")
    args = parser.parse_args()
    try:
        result = evaluate(args.csv, args.since, args.until)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    json.dump(result, sys.stdout, indent=2, allow_nan=False)
    print()


if __name__ == "__main__":
    main()
