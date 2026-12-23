"""Build an offline review panel using full, intact SPL throws. No score is generated."""
import argparse
import base64
import csv
import gzip
import hashlib
import json
import random
from pathlib import Path
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parent
SEED = 20261221
BEFORE, AFTER = 72, 36
FINGERS = ("FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH")
SIDES = ("LEFT", "RIGHT")
ARM_LEG = ("SHOULDER", "ELBOW", "WRIST", "HIP", "KNEE", "ANKLE")
EXTREMITIES = ("BIG_TOE", "SMALL_TOE", "HEEL", "THUMB", "PINKY")
HEAD_TRUNK = ("NOSE", "LEFT_EYE", "RIGHT_EYE", "LEFT_EAR", "RIGHT_EAR", "NECK", "MID_HIP")
HAND = [f"{f}_FINGER_{joint}" for f in FINGERS
        for joint in (("CMC", "MCP", "IP", "DISTAL") if f == "FIRST"
                      else ("MCP", "PIP", "DIP", "DISTAL"))]
MARKS = ["BALL", *HEAD_TRUNK] + [f"{side}_{mark}" for side in SIDES
                                  for mark in (*ARM_LEG, *EXTREMITIES, *HAND)]
CACHED = ["BALL"] + [f"{side}_{mark}" for side in SIDES
                     for mark in (*ARM_LEG, *(f"{f}_FINGER_DISTAL" for f in FINGERS))]


def sample(folder):
    with (folder / "manifest.csv").open(encoding="utf-8-sig", newline="") as stream:
        inventory = list(csv.DictReader(stream))
    anchors = {}
    with gzip.open(folder / "trials.csv.gz", "rt", encoding="utf-8") as stream:
        for case in csv.DictReader(stream):
            if float(case["hz"]) != 60 or float(case["threshold"]) != 0.32:
                continue
            number, anchor = int(case["row_id"]), int(case["anchor"])
            trial = inventory[number]
            if (case["player"], case["trial"]) != (trial["player"], trial["trial"]) or int(trial["hz"]) != 60:
                raise ValueError(f"Manifest mismatch for row {number}")
            if anchors.setdefault(number, anchor) != anchor:
                raise ValueError(f"Inconsistent anchor for row {number}")
    people = sorted({inventory[n]["player"] for n in anchors})
    if len(anchors) != 457 or len(people) != 5:
        raise ValueError("This pilot requires 457 eligible 60 Hz throws from five people.")
    rng, selected = random.Random(SEED), []
    for person in people:
        eligible = sorted((n for n in anchors if inventory[n]["player"] == person),
                          key=lambda n: int(inventory[n]["trial"].lstrip("T")))
        selected.extend(rng.sample(eligible[20:], 6))
    rng.shuffle(selected)
    return inventory, anchors, selected


def encode(coords, frames):
    # Include the 69 archived body landmarks. Use the pipeline cache for its 23 channels.
    series = np.zeros((len(frames), len(MARKS), 3), dtype=np.float64)
    for j, key in enumerate(MARKS[1:], 1):
        series[:, j] = np.asarray([f["data"]["player"][key] for f in frames], float) * 0.3048
    cached_ids = [MARKS.index(key) for key in CACHED]
    if not np.allclose(series[:, cached_ids[1:]], coords[:, 1:], atol=1e-6):
        raise ValueError("Coordinates differ between the cache and source archive.")
    series[:, cached_ids] = coords
    # Remove future ball samples before packing the bytes, not just before drawing.
    series[BEFORE + 1:, 0] = 0.0
    if not np.isfinite(series).all():
        raise ValueError("Incomplete markers in the selected clip.")
    # Subtract a single constant origin. Do not centre each frame or filter the trace.
    series[:, :, :2] -= np.median(series[:, MARKS.index("MID_HIP"), :2], axis=0)
    # SPL includes a small number of reverse-facing records.
    if np.median(series[:, MARKS.index("LEFT_HIP"), 1] - series[:, MARKS.index("RIGHT_HIP"), 1]) < 0:
        series[:, :, :2] *= -1
    series[BEFORE + 1:, 0] = 0.0
    mm = np.rint(series * 1000)
    if np.max(np.abs(mm)) > 32767 or len(series) != BEFORE + AFTER + 1:
        raise ValueError("Clip does not fit the playback format.")
    return base64.b64encode(mm.astype("<i2").tobytes()).decode("ascii")


def build(folder, archive, out):
    if out == ROOT or ROOT in out.parents:
        raise ValueError("Keep the generated HTML and key files outside the repository.")
    inventory, anchors, selected = sample(folder)
    cache = np.load(folder / "cache.npy", mmap_mode="r", allow_pickle=False)
    if cache.shape != (len(inventory), 240, len(CACHED), 3):
        raise ValueError("Unexpected cache layout.")
    clips, key = [], []
    with ZipFile(archive) as zf:
        names = {f[f.index("basketball/"):]: f for f in zf.namelist() if "basketball/freethrow/data/" in f}
        for i, n in enumerate(selected, 1):
            trial, anchor = inventory[n], anchors[n]
            blob = zf.read(names[trial["path"]])
            if hashlib.sha256(blob).hexdigest() != trial["sha256"]:
                raise ValueError(f"Source checksum mismatch for row {n}")
            src = json.loads(blob)
            window = slice(anchor - BEFORE, anchor + AFTER + 1)
            code = f"FT{i:03d}"
            clips.append({"id": code, "payload": encode(cache[n, window], src["tracking"][window])})
            key.append([code, trial["player"], n, trial["trial"], anchor])
    packed = json.dumps(dict(markers=MARKS, clips=clips, before=BEFORE, after=AFTER, hz=60), separators=(",", ":"))
    digest = hashlib.sha256(packed.encode("ascii")).hexdigest()[:16]
    page = (ROOT / "template.html").read_text(encoding="utf-8")
    if page.count("__CLIP_JSON__") != 1 or page.count("__SET_ID__") != 1:
        raise ValueError("Invalid template.")
    page = page.replace("__CLIP_JSON__", packed).replace("__SET_ID__", digest)
    page = page.replace("__STYLE__", (ROOT / "style.css").read_text(encoding="utf-8"))
    page = page.replace("__SCRIPT__", "\n".join((ROOT / p).read_text(encoding="utf-8")
                                              for p in ("pose.js", "review.js")))
    out.mkdir(exist_ok=True, parents=True)
    (out / "OpenShotScore.html").write_text(page, encoding="utf-8")
    for name, headers in (("key", ["shot_id", "player_id", "row_id", "trial", "anchor"]),
                          ("shots", ["shot_id", "player_id"])):
        with (out / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(r[:len(headers)] for r in key)
    print(f"{len(clips)} anonymous clips. Set {digest}. Reviewers receive only {out / 'OpenShotScore.html'}.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True, help="Folder with manifest.csv, cache.npy and trials.csv.gz")
    ap.add_argument("--archive", type=Path, help="Pinned SPL repository ZIP. Defaults to SOURCE/spl.zip")
    ap.add_argument("--out", type=Path, required=True, help="Private output path outside this repository")
    args = ap.parse_args()
    build(args.source, args.archive or args.source / "spl.zip", args.out.resolve())
