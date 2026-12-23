"""Fit and evaluate an exploratory coach-score baseline after real ratings arrive."""
import argparse
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from validate import parse_ratings, panel, read_manifest
from profile import FEATURES


def leave_one_player_out(x, y, players):
    """Regularization is fixed in advance. Each training player has unit weight."""
    x, y, players = np.asarray(x,float), np.asarray(y,float), np.asarray(players)
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Incomplete matrix")
    if len(set(players)) < 3:
        raise ValueError("Need at least three players with complete expert panels")
    out = np.zeros((len(x), 2))
    for p in sorted(set(players)):
        test = players == p
        a, b, g = x[~test], y[~test], players[~test]
        weights = np.array([1 / (g == q).sum() for q in g])
        mu = np.average(a, axis=0, weights=weights)
        scale = np.sqrt(np.average((a-mu)**2, axis=0, weights=weights))
        scale[scale < 1e-8] = 1.
        z = (a-mu)/scale
        mean = np.average(b, weights=weights)
        beta = np.linalg.solve((z.T*weights)@z + np.eye(x.shape[1]),
                               (z.T*weights)@(b-mean))
        out[test, 0] = mean
        out[test, 1] = np.clip(mean + (x[test]-mu)/scale @ beta, 0, 100)
    return out


def run(args):
    out = args.out.resolve()
    if Path(__file__).resolve().parent in [out, *out.parents]:
        raise ValueError("Keep participant-level output outside the repository")
    shots = read_manifest(args.manifest)
    raters = panel(args.raters)
    totals, _ = parse_ratings(args.forms, shots, raters)
    key = pd.read_csv(args.key, dtype={'player_id':str, 'shot_id':str})
    if key.shot_id.duplicated().any() or key.row_id.duplicated().any():
        raise ValueError("Duplicated trial")
    if dict(zip(key.shot_id, key.player_id)) != shots:
        raise ValueError("Manifest does not match key")
    features = pd.read_csv(args.features)
    rows = key.merge(features, on='row_id', validate='one_to_one', suffixes=('_key','_raw'))
    if (len(rows)!=len(shots) or not (rows.player == rows.player_id).all()
            or not (rows.trial_key == rows.trial_raw).all() or not (rows['set']=='evaluation').all()):
        raise ValueError("Mismatched trial, participant or split")
    rows['expert_mean'] = [np.mean([totals[s,r] for r in raters])
                           if all(totals[s,r] is not None for r in raters) else np.nan
                           for s in rows.shot_id]
    good = rows.loc[rows.expert_mean.notna()].copy()
    preds = leave_one_player_out(good[FEATURES], good.expert_mean, good.player_id)
    out.mkdir(parents=True, exist_ok=False)
    for col, method in enumerate(['training_mean','ridge']):
        z = rows[['shot_id']].copy()
        z.loc[good.index, 'model_score'] = preds[:, col]
        z.to_csv(out/(method+'.csv'), index=False, na_rep='NA', float_format='%.9f')
    print(f'{len(good)}/{len(rows)} complete trials in {good.player_id.nunique()} held-out player folds.')


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['key','features','manifest','out']:
        ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--forms', nargs='+', required=True)
    ap.add_argument('--raters', nargs='+', required=True)
    run(ap.parse_args())
