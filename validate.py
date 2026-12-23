"""OpenShotScore expert study. Python 3.9+, standard library, no network access."""
import argparse
import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean


WEIGHTS = dict(balance=15, legs=15, arm=20, coordination=20, release=20, follow=10)
FORM = ["shot_id", "rater_id", *WEIGHTS, "reason"]
REVIEW = ["rater_id", "item", "relevance", "comment"]


def records(path, header):
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != header:
            raise ValueError(f"{path} requires {','.join(header)}")
        for cells in reader:
            if not cells:
                continue
            if len(cells) != len(header):
                raise ValueError(f"{path} line {reader.line_num} has the wrong column count")
            yield dict(zip(header, (value.strip() for value in cells)))


def code(value):
    if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value) or value == "NA":
        raise ValueError(f"Invalid anonymized ID {value!r}")
    return value


def panel(raters):
    codes = [code(r) for r in raters]
    if len(codes) < 2 or len(set(codes)) != len(codes):
        raise ValueError("List at least two independent raters, without duplicates")
    return codes


def read_manifest(path):
    shots = {}
    for row in records(path, ["shot_id", "player_id"]):
        shot = code(row["shot_id"])
        if shot in shots:
            raise ValueError(f"Duplicate shot in manifest {shot}")
        shots[shot] = code(row["player_id"])
    if not shots:
        raise ValueError("No shots in manifest")
    return shots


def prepare(shots, raters, folder, seed):
    """IDs and randomized order only. No player identities or scores on the forms."""
    folder = Path(folder)
    folder.mkdir(exist_ok=False, parents=True)
    for i, rater in enumerate(raters, start=1):
        order = sorted(shots)
        random.Random(f"{seed}-{rater}").shuffle(order)
        with (folder / f"ratings_{i:02}.csv").open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(FORM)
            writer.writerows([shot, rater, *([""] * 7)] for shot in order)
    return {"shots_per_rater": len(shots), "raters_in_file_order": raters, "seed": seed}


def parse_ratings(paths, shots, raters):
    totals, absent = {}, Counter(dict.fromkeys(WEIGHTS, 0))
    for path in paths:
        for row in records(path, FORM):
            key = shot, rater = row["shot_id"], row["rater_id"]
            if shot not in shots or rater not in raters or key in totals:
                raise ValueError(f"Unlisted or duplicate rating {key}")
            total = 0
            missing = False
            for item, weight in WEIGHTS.items():
                value = row[item]
                if value == "NA":
                    if row["reason"] in ("", "NA"):
                        raise ValueError(f"{key} needs a reason for NA")
                    missing = True
                    absent[item] += 1
                elif value in ("1", "2", "3", "4", "5"):
                    total += weight * (int(value) - 1) / 4
                else:
                    raise ValueError(f"{key} {item} requires 1 to 5 or NA")
            totals[key] = None if missing else total
    for shot in shots:
        for rater in raters:
            if (shot, rater) not in totals:
                raise ValueError(f"Missing rating row for {shot}, {rater}")
    return totals, dict(absent)


def read_predictions(path, shots):
    scores = {}
    for row in records(path, ["shot_id", "model_score"]):
        shot, value = row["shot_id"], row["model_score"]
        if shot not in shots or shot in scores:
            raise ValueError(f"Unlisted or duplicate prediction {shot}")
        if value == "NA":
            scores[shot] = None
        else:
            score = float(value)
            if not math.isfinite(score) or not 0 <= score <= 100:
                raise ValueError(f"{shot} requires a score from 0 to 100 or NA")
            scores[shot] = score
    return scores


def content(paths, raters):
    relevance = {}
    for path in paths:
        for row in records(path, REVIEW):
            key = rater, item = row["rater_id"], row["item"]
            if rater not in raters or item not in WEIGHTS or key in relevance:
                raise ValueError(f"Unlisted or duplicate review {key}")
            if row["relevance"] not in ("1", "2", "3", "4"):
                raise ValueError(f"{key} requires a relevance rating from 1 to 4")
            relevance[key] = int(row["relevance"]) >= 3
    if len(relevance) != len(WEIGHTS) * len(raters):
        raise ValueError("Every reviewer must rate all six items")
    counts = {item: sum(relevance[r, item] for r in raters) for item in WEIGHTS}
    proportions = {item: count / len(raters) for item, count in counts.items()}
    return {"reviewers": len(raters), "endorsed_3_or_4": counts, "I_CVI": proportions,
            "S_CVI_Ave": fmean(proportions.values()),
            "S_CVI_UA": fmean(p == 1 for p in proportions.values())}


def icc(matrix):
    """Two-way absolute agreement, rows are throws and columns are fixed across rows."""
    n = len(matrix)
    if n < 2:
        return None, None
    k = len(matrix[0])
    rows = list(map(fmean, matrix))
    cols = list(map(fmean, zip(*matrix)))
    overall = fmean(rows)
    ms_r = k * sum((m - overall) ** 2 for m in rows) / (n - 1)
    ms_c = n * sum((m - overall) ** 2 for m in cols) / (k - 1)
    residual = sum((x - r - c + overall) ** 2
                   for row, r in zip(matrix, rows) for x, c in zip(row, cols))
    ms_e = residual / ((n - 1) * (k - 1))
    bias_term = (ms_c - ms_e) / n
    single = ms_r + (k - 1) * ms_e + k * bias_term
    average = ms_r + bias_term
    return tuple((ms_r - ms_e) / d if d > 1e-12 else None for d in (single, average))


def centered_ranks(values):
    """Average tied ranks, centered at zero."""
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        for index in order[i:j]:
            ranks[index] = (i + j - len(values)) / 2
        i = j
    return ranks


def spearman(x, y):
    a, b = centered_ranks(x), centered_ranks(y)
    norm = math.sqrt(sum(i*i for i in a) * sum(i*i for i in b))
    return sum(i*j for i, j in zip(a, b)) / norm if norm else None


def metrics(clusters, has_model):
    matrix = [row for block in clusters for row, _ in block if row is not None]
    single, mean_k = icc(matrix)
    result = {"icc_A_1": single, "icc_A_k": mean_k}
    if has_model:
        x, y, player_maes = [], [], []
        for block in clusters:
            errors = []
            for row, score in block:
                if row is not None and score is not None:
                    ref = fmean(row)
                    x.append(ref)
                    y.append(score)
                    errors.append(abs(score - ref))
            if errors:
                player_maes.append(fmean(errors))
        delta = [b - a for a, b in zip(x, y)]
        result.update(mae=fmean(map(abs, delta)) if delta else None,
                      rmse=math.sqrt(fmean(d*d for d in delta)) if delta else None,
                      mean_model_minus_panel=fmean(delta) if delta else None,
                      player_equal_mae=fmean(player_maes) if delta else None,
                      spearman=spearman(x, y))
    return result


def bootstrap(clusters, has_model, rounds, seed, observed):
    """Resample players. Retain all throws and all raters within each draw."""
    if rounds == 0 or len(clusters) < 2:
        return None
    rng = random.Random(seed)
    values = {key: [] for key in observed}
    for _ in range(rounds):
        draw = rng.choices(clusters, k=len(clusters))
        for key, value in metrics(draw, has_model).items():
            if value is not None:
                values[key].append(value)

    def quantile(data, p):
        pos = (len(data) - 1) * p
        i, j = math.floor(pos), math.ceil(pos)
        return data[i] + (pos - i) * (data[j] - data[i])

    out = {}
    for key, data in values.items():
        data.sort()
        valid = observed[key] is not None and len(data) >= 0.95 * rounds
        out[key] = {"valid_draws": len(data), "percentile_95":
                    [quantile(data, .025), quantile(data, .975)] if valid else None}
    return {"rounds": rounds, "seed": seed, "intervals": out}


def analyze(shots, raters, paths, predictions=None, rounds=2000, seed=1841):
    if rounds < 0:
        raise ValueError("Bootstrap rounds must be nonnegative")
    totals, absent = parse_ratings(paths, shots, raters)
    has_model = predictions is not None
    model = read_predictions(predictions, shots) if has_model else {}
    groups = defaultdict(list)
    for shot, player in sorted(shots.items()):
        row = [totals[shot, rater] for rater in raters]
        groups[player].append((None if None in row else row, model.get(shot)))
    clusters = list(groups.values())
    n = len(shots)
    complete = sum(row is not None for block in clusters for row, _ in block)
    paired = sum(row is not None and pred is not None
                 for block in clusters for row, pred in block)
    panel_players = sum(any(row is not None for row, _ in g) for g in clusters)
    matched_players = sum(any(r is not None and p is not None for r, p in g) for g in clusters)
    coverage = {"panel_complete": complete, "complete_over_all": complete / n,
                "players_with_complete_panel": panel_players, "na_by_item": absent}
    if has_model:
        usable = sum(score is not None for score in model.values())
        coverage.update(prediction_rows_missing=n-len(model), declared_na=len(model)-usable,
                        model_usable=usable, model_over_all=usable/n, matched=paired,
                        matched_over_all=paired/n, matched_over_complete=paired/complete if complete else None,
                        players_matched=matched_players)
    observed = metrics(clusters, has_model)
    intervals = bootstrap(clusters, has_model, rounds, seed, observed)
    if intervals:
        for name, entry in intervals["intervals"].items():
            if (panel_players if name.startswith("icc_") else matched_players) < 2:
                entry["percentile_95"] = None
    return {"shots": n, "players": len(clusters), "raters": len(raters), "weights": WEIGHTS,
            "coverage": coverage, "metrics": observed, "player_bootstrap": intervals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    prep = tasks.add_parser("prepare", help="Randomize blank rating sheets")
    ratings = tasks.add_parser("ratings", help="Analyze blinded expert ratings")
    review = tasks.add_parser("content", help="Summarize relevance reviews")
    for task in (prep, ratings, review):
        task.add_argument("--raters", nargs="+", required=True, help="Expected independent rater IDs")
    for task in (prep, ratings):
        task.add_argument("--manifest", required=True)
        task.add_argument("--seed", type=int, default=1841)
    prep.add_argument("--out", required=True, help="New output directory")
    ratings.add_argument("--forms", nargs="+", required=True)
    ratings.add_argument("--predictions")
    ratings.add_argument("--bootstrap", type=int, default=2000)
    review.add_argument("--forms", nargs="+", required=True)
    args = parser.parse_args()
    try:
        raters = panel(args.raters)
        if args.task == "prepare":
            result = prepare(read_manifest(args.manifest), raters, args.out, args.seed)
        elif args.task == "content":
            result = content(args.forms, raters)
        else:
            result = analyze(read_manifest(args.manifest), raters, args.forms,
                             args.predictions, args.bootstrap, args.seed)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
