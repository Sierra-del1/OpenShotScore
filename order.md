# Does elbow reconstruction preserve the order of peak extension?

This exploratory analysis asks whether two movements retain their measured order when samples of the right elbow disappear. The comparison target is the unmasked motion capture record. An order label describes the timing of two angular velocity peaks. It carries no judgment about good or bad free-throw technique.

## Reproduction

Use Python 3.9 or later. The order analysis uses only the standard library. Rebuild the session records with the project’s extraction and reconstruction scripts, or point `--input` to the resulting `trials.csv.gz` in another folder. Run from the repository root.

```sh
python run_order.py --input ../private_run/trials.csv.gz --out ../private_run/results
python -m unittest discover -p "test_order.py" -v
```

The reader filters the 0.32 m wrist–ball crossing rule, checks the frame grid, confirms a common reference across methods and requires six reconstructions of each of nine masks per throw. The released experiment includes 457 eligible 60 Hz throws from five participants and 125 earlier 30 Hz throws from one returning participant. Each throw contributes three mask centres (−400, −100 and 0 ms) crossed with three durations (66.7, 133.3 and 200 ms). Masks are repeated comparisons within throws and players. Counts describe these records and give no independent-trial significance test.

## Definition

Let the signed lag equal the peak elbow extension frame minus the peak knee extension frame. The intact knee peak is shared by all reconstructions. Convert the exported lag and signed peak displacement to integer frames separately before adding them.

```text
L = round(ref_lag_ms × Hz / 1000)
D = round(peak_delta_ms × Hz / 1000)
estimated lag = L + D
```

This addition recovers the reconstructed elbow frame minus the knee frame. For a tolerance of t frames, a lag greater than t means knee first. A lag less than −t means elbow first. All other values are ties. A change occurs when the intact and reconstructed lags have different labels at the same tolerance. A direct reversal exchanges elbow first and knee first. All remaining changes involve a tie.

Exact ties use t = 0. The two additional settings use t = 1 and t = 2 to examine sensitivity to the definition. Each tolerance moves the class boundaries on **both** records. More tolerance can increase disagreement. At 60 Hz, 1 and 2 frames correspond to 16.7 and 33.3 ms. At 30 Hz, they correspond to 33.3 and 66.7 ms. None is a validated coaching threshold. A shift of at least 50 ms is counted separately from ordering.

## Results of the 60 Hz experiment

Counts are pooled over 4,113 matched masks per method. Mean absolute peak displacement weights each participant equally.

| Method | Absolute shift (ms) | Shifts ≥50 ms | Changes at t = 0 | Direct reversals at t = 0 | Changes at t = 1 | Changes at t = 2 |
|---|---:|---:|---:|---:|---:|---:|
| Linear | 19.460 | 464 | 458 | 203 | 482 | 367 |
| PCHIP | 7.621 | 82 | 217 | 35 | 234 | 187 |
| Natural spline | 3.573 | 33 | 96 | 6 | 125 | 123 |
| Shoulder | 3.053 | 15 | 97 | 4 | 129 | 108 |
| Wrist | 4.165 | 21 | 101 | 4 | 133 | 131 |
| Shoulder and wrist | 3.127 | 8 | 96 | 1 | 124 | 109 |

At exact ties, the spline and the two-joint correction each changed 96 labels (2.33%). They shared 68 changes, with 28 additional changes unique to each method. In four shared changes the two reconstructions assigned different incorrect labels. The 96 changes spanned 65 distinct throws for the spline and 54 for the correction. Equal-player mean change rates were 2.271% and 2.250%.

All 96 changes under the two-joint correction came from P04 (32) and P05 (64). For 4, 8 and 12 missing frames the corresponding counts were 11, 23 and 62, each out of 1,371. No order change occurred in the early masks (−400 ms). Of the remaining masks, 69 changes arose at −100 ms and 27 at 0 ms.

The 30 Hz session is reported separately. All 125 intact throws were knee first under exact ties. Both the spline and two-joint correction retained that category for all 1,125 masks. At a tolerance of one 30 Hz frame, changes numbered 13 and 27, respectively. The single participant and different session preclude attributing differences to sampling frequency alone.

## Selective reporting and coverage

A review rule defers an order label whenever the specified reconstructions disagree. The rule sees only the reconstructed labels. Agreement can still preserve a shared error. The analysis keeps all four settings and all three tolerances to make the trade-off visible.

| Required agreement at 60 Hz, t = 0 | Retained masks | Coverage | Changes among retained masks | Change rate among retained masks |
|---|---:|---:|---:|---:|
| Report all two-joint estimates | 4,113 | 100% | 96 | 2.33% |
| Spline and two-joint | 4,053 | 98.54% | 64 | 1.58% |
| Above plus shoulder-only and wrist-only | 4,009 | 97.47% | 45 | 1.12% |
| All six methods | 3,635 | 88.38% | 15 | 0.41% |

Under four-method agreement, 104 masks were deferred, including 51 of the 96 changes. The remaining 45 changes still require interpretation. Coverage was 3,683/3,726 for knee-first masks, 207/252 for ties and 119/135 for elbow-first masks. All 15 elbow-first throws and 27 of 28 same-frame throws came from P05. This concentration limits comparisons across order categories. With all six methods, only 124 of 252 same-frame masks were retained.

The screen changes the set that receives a decision. A lower conditional change rate does not establish better reconstruction of deferred masks. The settings were examined on this archive and would need independent assessment before use for coaching.

## Output files

All rates are fractions between 0 and 1. Select `stratum=overall` for session totals. Rows grouped by player, gap length in frames, mask offset in milliseconds and intact order describe overlapping views of those totals. Do not pool strata. A missing reference stratum means that category did not occur. The confusion table preserves zero-count cells.

- [order_metrics.csv](order_metrics.csv) gives per-method changes, distinct affected throws, direct reversals, timing shifts and counts of shifts ≥50 ms. Absolute peak displacement and ≥50 ms counts do not depend on tie tolerance.
- [order_paired.csv](order_paired.csv) cross-tabulates changes for the natural spline and two-joint correction on the same masks. `different_predictions` also counts disagreements where both methods changed the intact label.
- [order_confusion.csv](order_confusion.csv) compares each method with intact order using all nine reference and prediction combinations.
- [order_screening.csv](order_screening.csv) uses `all`, `two`, `four` and `six` for the rows in the coverage table. Pooled risk is changes divided by retained masks. A blank risk means zero retained masks. Macro coverage averages over represented players. Macro risk averages only over players with retained masks, recorded as `retained_players`.

Pooled metrics weight each mask equally. Macro metrics first average within each player and then give the represented players equal weight. The screens use no accuracy weights and no learned cutoffs.

Source data from [MLSE Sport Performance Lab, SPL Open Data](https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/d510cc472f80efa867def667f6b3d806085cc94d/basketball/freethrow). Derived tables reflect controlled elbow masking, reconstruction and peak-order analysis. See [source terms](SPL_LICENSE.txt) and [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
