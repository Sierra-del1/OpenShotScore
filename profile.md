# Personal movement similarity

The personal index describes a throw's similarity to earlier movement. A player who consistently repeats an ineffective pattern can have high similarity. The expert evaluation is a separate collection.

## Measurements at 60 Hz

The final sustained crossing of the 0.32 m ball-to-nearest-wrist distance during upward motion defines frame 0. Frame numbers below are relative. We analyse the right side consistently, with no assumption about individual handedness. Angles use the arctangent of the cross-product magnitude and dot product. A degenerate segment stops the calculation.

| Descriptor | Definition | Scale floor | Weight |
|---|---|---:|---:|
| Trunk sway | Range of lateral tilt of the vector from hip midpoint to shoulder midpoint, frames −30 to 0 | 0.1° | 15 |
| Knee rise | Knee angle at 0 minus its minimum over −30 to 0 | 0.1° | 15 |
| Forearm lateral inclination | Mean absolute angle of the elbow-to-wrist vector out of the court xz plane, −12 to 0 | 0.1° | 20 |
| Elbow lag | Frame of peak elbow extension velocity minus frame of peak knee extension velocity, −30 to +6 with a centred two-frame half-span | 1 frame | 20 |
| Relative wrist height | Vertical wrist–shoulder difference at 0 divided by trunk length | 0.001 | 20 |
| Follow-through angle | Mean elbow angle from +3 to +9 | 0.1° | 10 |

All bounds are inclusive. These features operationalize observable aspects of movement. They do not measure force, provide exact release timing or reproduce the six human ratings.

For each descriptor j, the first 20 eligible throws per player give the median m and scale s = max(1.4826 × median absolute deviation, floor). A throw x receives the similarity index

```text
z[j] = (x[j] - m[j]) / s[j]
similarity = sum_j weight[j] / (1 + z[j]^2)
```

It is bounded by 0 and 100 and reaches 100 at the six reference medians. The floors prevent divisions by very small spreads. The weights and floors are engineering choices. No coach or outcome labels determined them. In the isolated elbow experiment, three of six components can change. This limits the interpretation of a small overall shift.

## Repeated-measure design

The reconstruction fit excludes each evaluation player. Calibration uses only the same player's early intact records. First-10 and equal-weight comparisons use the same 357 later throws. The other-player comparison uses the first 20 eligible throws from each of the other four players. The earlier 30 Hz session does not enter these profiles.

- `profile_players.csv` gives evaluation counts, makes, medians, means by outcome and within-player AUC (half credit for ties). An AUC of 0.543 for the personal 20-throw index is the mean across five players, with a range of 0.306–0.640. It measures outcome ranking only.
- `profile_conditions.csv` gives signed and absolute changes per player, method, interval location and length. Each cell contains all later throws for that player. The signed difference is reconstructed minus intact.
- `profile_robustness.csv` weights players and the nine conditions equally for MAE, bias and squared error. RMSE is the square root of the averaged MSE. Counts pool masks. The five-point threshold is descriptive.
- `personal20`, `personal10`, `equal20` and `other4` respectively denote the main reference, 10-shot reference, equally weighted 20-shot reference and 80-shot reference from the other players. Scales differ across references. A smaller shift alone does not establish better discrimination.
