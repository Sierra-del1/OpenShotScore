"""Six kinematic descriptors and a personalised repeatability index for SPL.
Only the local output directory contains shot-level data. Run in extract.py's
output directory after running analyze.py. No expert scores are inferred here.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.stats import rankdata

FEATURES = ['trunk_sway_deg', 'knee_rise_deg', 'forearm_lateral_deg',
            'elbow_lag_frames', 'wrist_rise_ratio', 'follow_angle_deg']
WEIGHTS = np.array([15., 15., 20., 20., 20., 10.])
FLOORS = np.array([0.1, 0.1, 0.1, 1., 0.001, 0.1])
CENTRE = 40  # 60 Hz, origin at t=0


def angle(points):
    a = points[:, :, 0] - points[:, :, 1]
    b = points[:, :, 2] - points[:, :, 1]
    if (np.linalg.norm(a, axis=2) < 1e-7).any() or (np.linalg.norm(b, axis=2) < 1e-7).any():
        raise ValueError("Degenerate bone segment")
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(a, b), axis=2), (a*b).sum(2)))


def velocity_peak(a):
    # Centered +/-2 frames, from -500 to +100 ms inclusive.
    return np.argmax(a[:, 12:49] - a[:, 8:45], axis=1) + 10


def features(d, left):
    """Arrays [throw, time, shoulder/elbow/wrist/hip/knee/ankle, xyz], metres.
    SPL court axes: z vertical, y lateral. Right-side analysis throughout.
    """
    if not (np.isfinite(d).all() and np.isfinite(left[:, :, [0,3]]).all()):
        raise ValueError("Missing required coordinates")
    if d.shape[1] != 57:
        raise ValueError("Expected 57 samples at 60 Hz")
    arm, leg = angle(d[:, :, :3]), angle(d[:, :, 3:6])
    trunk = ((d[:, :, 0] + left[:, :, 0]) - (d[:, :, 3] + left[:, :, 3])) / 2
    torso = np.linalg.norm(trunk, axis=2)
    if (torso < 1e-7).any():
        raise ValueError("Invalid torso")
    sway = np.degrees(np.arctan2(trunk[:, 10:41, 1], trunk[:, 10:41, 2]))
    forearm = d[:, 28:41, 2] - d[:, 28:41, 1]
    lateral = np.degrees(np.arctan2(abs(forearm[:, :, 1]),
                                     np.hypot(forearm[:, :, 0], forearm[:, :, 2])))
    return np.column_stack((
        np.ptp(sway, axis=1),
        leg[:, CENTRE] - leg[:, 10:41].min(1),
        lateral.mean(1),
        velocity_peak(arm) - velocity_peak(leg),
        (d[:, 40, 2, 2] - d[:, 40, 0, 2]) / torso[:, 40],
        arm[:, 43:50].mean(1)
    ))


def profile(base):
    if not np.isfinite(base).all() or len(base) < 10:
        raise ValueError("Incomplete calibration")
    centre = np.median(base, axis=0)
    variability = 1.4826 * np.median(np.abs(base - centre), axis=0)
    return centre, np.maximum(variability, FLOORS)


def contributions(x, ref):
    centre, scale = ref
    if not np.isfinite(x).all() or np.any(scale <= 0):
        raise ValueError("No score on invalid input")
    return 1 / (1 + ((x - centre) / scale) ** 2)


def auc(made, value):
    """Within-player probability of a higher score on makes, ties worth 1/2."""
    hit = np.asarray(made, dtype=bool)
    n, k = int(hit.sum()), int((~hit).sum())
    if not n*k:
        return np.nan
    return (rankdata(value)[hit].sum() - n*(n+1)/2) / (n*k)


def main(out):
    import analyze as a
    ids, anchors, _, right = a.assemble(60, .32)
    left = a.v[ids[:, None], anchors[:, None]+np.arange(-40, 17), 0, :6]
    data = features(right, left)
    meta = a.m.loc[ids, ['player', 'trial', 'result']].copy()
    meta.index.name = 'row_id'
    assert len(ids) == 457 and set(meta.result) == {'made', 'missed'}
    assert all(g.trial.is_monotonic_increasing for p,g in meta.groupby('player'))
    groups = meta.player.to_numpy()
    players = sorted(set(groups))
    seq = meta.groupby('player').cumcount().to_numpy()
    use = seq >= 20
    assert use.sum() == 357
    refs = {}
    for mode in ('personal20', 'personal10', 'other4'):
        n = 10 if mode == 'personal10' else 20
        for p in players:
            source = (seq < n) & ((groups != p) if mode == 'other4' else (groups == p))
            assert not np.any(source & use)
            refs[mode, p] = profile(data[source])
    summaries, drift = [], []
    details = pd.DataFrame(data, columns=FEATURES, index=meta.index).join(meta)
    details['set'] = np.where(use, 'evaluation', 'calibration')
    def components(x, mode):
        z = np.full_like(x, np.nan)
        for p in players:
            m = (groups == p) & use
            z[m] = contributions(x[m], refs[mode,p])
        return z
    variants = [('personal20', WEIGHTS), ('personal10', WEIGHTS),
                ('other4', WEIGHTS), ('equal20', np.ones(6)*100/6)]
    for mode, w in variants:
        c = components(data, 'personal20' if mode == 'equal20' else mode)
        values = c @ w
        details[mode] = values
        if mode == 'personal20':
            for j, col in enumerate(FEATURES):
                details['match_'+col] = 100*c[:, j]
        for p in players:
            m = (groups == p) & use
            made = meta.result.to_numpy()[m] == 'made'
            v = values[m]
            summaries.append(dict(profile=mode, player=p, n=len(v), made=made.sum(),
                                  median=np.median(v), mean_made=v[made].mean(),
                                  mean_missed=v[~made].mean(), auc=auc(made, v)))
    details.to_csv('local_features.csv', float_format='%.10g')
    co = pd.read_csv('weights.csv').set_index(['held_out','units30'])
    for l in (2,4,6):
        c = np.stack([co.loc[(p,l)].to_numpy() for p in groups])
        for t in (-400,-100,0):
            batch = a.full(60, .32, l, t)
            assert np.array_equal(ids, batch['ids'])
            for method, est in a.getpred(batch,c).items():
                d = right.copy()
                d[:,batch['pos'],1] = est
                x = features(d,left)
                assert np.array_equal(data[:,[0,1,4]], x[:,[0,1,4]])
                for mode,w in variants:
                    v = components(x,'personal20' if mode == 'equal20' else mode) @ w
                    for p in players:
                        m = use & (groups == p)
                        delta = v[m] - details[mode].to_numpy()[m]
                        drift.append(dict(profile=mode, method=method, player=p, gap_frames=l*2,
                                          centre_ms=t, masks=len(delta), mae=abs(delta).mean(),
                                          bias=delta.mean(), mse=np.mean(delta**2),
                                          above5=int((abs(delta)>=5).sum())))
    out.mkdir(exist_ok=True, parents=True)
    sh = pd.DataFrame(summaries)
    sh.to_csv(out/'profile_players.csv', index=False, float_format='%.10g')
    g = pd.DataFrame(drift)
    g.to_csv(out/'profile_conditions.csv', index=False, float_format='%.10g')
    z = g.groupby(['profile','method']).agg(masks=('masks','sum'),mae=('mae','mean'),
                    bias=('bias','mean'),mse=('mse','mean'),above5=('above5','sum')).reset_index()
    z['rmse'] = np.sqrt(z.pop('mse'))
    assert (z.masks == 3213).all()
    z.to_csv(out/'profile_robustness.csv', index=False, float_format='%.10g')
    print(sh[sh.profile=='personal20'].round(4).to_string(index=False))
    print(sh.groupby('profile').auc.mean())
    print(z[z.profile=='personal20'].round(4).to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args().out.resolve())
