"""Sensitivity of knee–elbow peak ordering to reconstruction. Python 3.9+."""
import argparse
import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import NamedTuple

METHODS = ("Linear", "PCHIP", "Spline", "Shoulder", "Wrist", "Paired")
GATES = {"all": ("Paired",), "two": ("Spline", "Paired"),
         "four": METHODS[2:], "six": METHODS}
LABELS = {-1: "elbow_first", 0: "tie", 1: "knee_first"}
OFFSETS = (-400, -100, 0)


class Mask(NamedTuple):
    hz: int
    player: str
    shot: int
    offset: int
    frames: int
    lag: int               # Intact elbow minus knee peak frame
    predicted: dict        # Reconstructed elbow minus intact knee peak, by method


def on_grid(ms, hz):
    value = float(ms) * hz / 1000
    if abs(value - round(value)) > 1e-6:
        raise ValueError(f"Off-grid timing {ms} ms at {hz} Hz")
    return round(value)


def order(lag, tolerance):
    return int(lag > tolerance) - int(lag < -tolerance)


def read_masks(path):
    """Pair by session, participant, throw, gap centre and length. Fail on partial designs."""
    predictions, references = defaultdict(dict), {}
    schedules = defaultdict(set)
    opener = gzip.open if Path(path).suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if float(row["threshold"]) != 0.32:
                continue
            hz, player, shot = int(row["hz"]), row["player"], int(row["row_id"])
            offset, length = int(row["offset"]), int(row["frames"])
            method = row["method"]
            if hz not in (30, 60) or method not in METHODS or not player:
                raise ValueError(f"Unexpected session or method at shot {shot}")
            lag = on_grid(row["ref_lag_ms"], hz)
            delta = on_grid(row["peak_delta_ms"], hz)
            if (on_grid(row["timing_ms"], hz) != abs(delta)
                    or int(row["shift50"]) != int(1000 * abs(delta) >= 50 * hz)
                    or on_grid(row["duration"], hz) != length):
                raise ValueError(f"Inconsistent timing at shot {shot}")
            ref = (player, row["trial"], row["anchor"], lag)
            if references.setdefault((hz, shot), ref) != ref:
                raise ValueError(f"Inconsistent reference at shot {shot}")
            key = hz, player, shot, offset, length, lag
            if method in predictions[key]:
                raise ValueError(f"Duplicate method {method} at {key}")
            # The knee is never masked. lag + delta exactly recovers the estimated lag.
            predictions[key][method] = lag + delta
            schedules[hz, shot].add((offset, length))
    if not predictions:
        raise ValueError("No masks for threshold 0.32 m")
    for (hz, shot), schedule in schedules.items():
        expected = {(o, f * hz // 30) for o in OFFSETS for f in (2, 4, 6)}
        if schedule != expected:
            raise ValueError(f"Incomplete or unexpected mask schedule at shot {shot}")
    masks = []
    for key, predicted in sorted(predictions.items()):
        if set(predicted) != set(METHODS):
            raise ValueError(f"Incomplete method set at {key}")
        masks.append(Mask(*key, predicted))
    return masks


def by(items, key):
    groups = defaultdict(list)
    for item in items:
        groups[key(item)].append(item)
    return sorted(groups.items())


def avg(values):
    return round(mean(values), 9) if values else ""


def rates(rows, values):
    """Pooled fraction or mean, then equal weight per player represented."""
    groups = defaultdict(list)
    for row, value in zip(rows, values):
        groups[row.player].append(value)
    return avg(values), avg([mean(v) for v in groups.values()])


def scores(rows, tol, method):
    true = [order(r.lag, tol) for r in rows]
    estimated = [order(r.predicted[method], tol) for r in rows]
    delta = [abs(r.predicted[method] - r.lag) for r in rows]
    changed = [a != b for a, b in zip(true, estimated)]
    extreme = [d * 1000 >= 50 * rows[0].hz for d in delta]
    flips = sum(a * b == -1 for a, b in zip(true, estimated))
    pooled, macro = rates(rows, changed)
    timing, timing_macro = rates(rows, [d * 1000 / rows[0].hz for d in delta])
    return dict(method=method, changes=sum(changed), reversals=flips,
                tie_changes=sum(changed)-flips,
                affected_throws=len({r.shot for r, c in zip(rows, changed) if c}),
                pooled_change_rate=pooled, macro_change_rate=macro,
                pooled_abs_ms=timing, macro_abs_ms=timing_macro,
                shifts_ge50ms=sum(extreme), macro_ge50_rate=rates(rows, extreme)[1])


def paired_comparison(rows, tol):
    counts = Counter()
    different = 0
    for r in rows:
        ref = order(r.lag, tol)
        a, b = (order(r.predicted[m], tol) for m in ("Spline", "Paired"))
        counts[a != ref, b != ref] += 1
        different += a != b
    return dict(both_match=counts[False, False], spline_only_changed=counts[True, False],
                paired_only_changed=counts[False, True], both_changed=counts[True, True],
                different_predictions=different)


def screening(rows, tol, methods):
    """Retain only unanimous predictions. Intact order is used after selection."""
    flags = [len({order(r.predicted[m], tol) for m in methods}) == 1 for r in rows]
    kept = [r for r, ok in zip(rows, flags) if ok]
    errors = [order(r.predicted["Paired"], tol) != order(r.lag, tol) for r in kept]
    all_errors = sum(order(r.predicted["Paired"], tol) != order(r.lag, tol) for r in rows)
    coverage, macro_coverage = rates(rows, flags)
    risk, macro_risk = rates(kept, errors)
    return dict(retained=len(kept), deferred=len(rows)-len(kept),
                retained_players=len({r.player for r in kept}),
                pooled_coverage=coverage, macro_coverage=macro_coverage,
                retained_changes=sum(errors), deferred_paired_changes=all_errors-sum(errors),
                pooled_risk=risk, macro_risk=macro_risk)


def tables(masks):
    out = defaultdict(list)
    for hz, session in by(masks, lambda r: r.hz):
        for tol in (0, 1, 2):
            protocol = dict(hz=hz, tolerance_frames=tol, tolerance_ms=round(tol*1000/hz, 6))
            strata = [("overall", "all", session)]
            for name, key in (("player", lambda r: r.player), ("frames", lambda r: r.frames),
                              ("offset_ms", lambda r: r.offset),
                              ("reference", lambda r: LABELS[order(r.lag, tol)])):
                strata.extend((name, label, rows) for label, rows in by(session, key))
            for name, label, rows in strata:
                group = dict(**protocol, stratum=name, level=label,
                             players=len({r.player for r in rows}),
                             throws=len({r.shot for r in rows}), masks=len(rows))
                for method in METHODS:
                    out["metrics"].append({**group, **scores(rows, tol, method)})
                out["paired"].append({**group, **paired_comparison(rows, tol)})
                for gate, members in GATES.items():
                    out["screening"].append(dict(**group, gate=gate, **screening(rows, tol, members)))
            for method in METHODS:
                counts = Counter((order(r.lag, tol), order(r.predicted[method], tol))
                                 for r in session)
                for a in LABELS:
                    for b in LABELS:
                        out["confusion"].append(dict(**protocol, method=method,
                            reference=LABELS[a], prediction=LABELS[b], masks=counts[a, b]))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="trials.csv.gz or trials.csv")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    summary = tables(read_masks(args.input))
    args.out.mkdir(exist_ok=True, parents=True)
    for name, records in summary.items():
        with (args.out / f"order_{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    for row in summary["metrics"]:
        if row["stratum"] == "overall" and row["tolerance_frames"] == 0:
            print("{hz} Hz {method:<9} changes {changes:>3}/{masks}, direct reversals "
                  "{reversals:>3}, mean absolute shift {macro_abs_ms:.3f} ms per player".format(**row))


if __name__ == "__main__":
    main()
