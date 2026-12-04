# mark-recapture-estimator

[![ci](https://github.com/andrew-myers-collab/mark-recapture-estimator/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/mark-recapture-estimator/actions/workflows/ci.yml)

Field crews often compute closed-population estimates by hand or in ad hoc spreadsheets. The small-sample bias and the confidence limits are easy to get wrong. This tool reads capture records, computes Lincoln-Petersen, Chapman, and Schnabel estimates with stated confidence limits, and checks the data for errors that make an estimate invalid. Python 3, standard library only.

## Quick start

```
python -m mark_recapture petersen --counts samples/petersen.csv && python -m mark_recapture schnabel --counts samples/schnabel.csv
python -m mark_recapture check --history samples/history.csv
python -m mark_recapture plan --guess 500 --marked 100
python -m unittest discover -s tests -t .
python tools/gen_samples.py        # rebuild samples/
```

Commands: `petersen`, `schnabel`, `check`, `plan`. Common options: `--ci auto|poisson|normal`, `--level 0.95`, `--format text|csv|json`, `--out FILE`. `petersen` also takes `--first S` and `--second S` (session names such as `S1`, `S3`; default `S1` and `S2`). Sessions between the two count as marking sessions. Sessions outside the window are ignored.
Exit codes: 0 no error finding, 1 an error finding fired, 2 usage or file error. Findings go to stderr for estimate commands and to stdout for `check`. `check` also accepts a folder and checks every CSV in it.

## Input files

Counts CSV, one row per session in time order: `session,caught,recaptured,released_marked`. `released_marked` is optional and defaults to `caught`.
History CSV, one row per animal: `animal_id,history,removed`. `history` is a 0/1 string with one character per session. `removed` is empty or the 1-based session in which the animal died or was kept.

## Formulas

M = marked animals at large at the second session, C = second-session catch, R = marked animals in C. For Schnabel: C_t, R_t, M_t (marked at large before session t), S = sum of C_t x M_t, R = sum of R_t.

| Item | Formula |
|---|---|
| M_t | M_1 = 0; M_(t+1) = M_t + released_t - R_t. Removed animals do not count after removal. |
| Lincoln-Petersen | N = M x C / R (n/a when R = 0) |
| Chapman (1951) | N = (M + 1)(C + 1) / (R + 1) - 1 |
| Seber variance | (M + 1)(C + 1)(M - R)(C - R) / ((R + 1)^2 (R + 2)); SE = sqrt(variance) |
| Schnabel, "+1" form | N = S / (R + 1); raw form S / R (n/a when R = 0) |
| Exact Poisson limits on r | lower L = 0 if r = 0, else lambda with P(X >= r) = a/2; upper U = lambda with P(X <= r) = a/2; bisection, tolerance 1e-9 |
| Chapman limits, Poisson | low = (M+1)(C+1)/(U+1) - 1; high = (M+1)(C+1)/(L+1) - 1 |
| Chapman limits, normal | N -/+ z x SE |
| Schnabel limits, Poisson | low = S/(U+1); high = S/(L+1) |
| Schnabel limits, normal | R_lo, R_hi = R -/+ z sqrt(R); low = S/(R_hi+1); high = S/(R_lo+1) |
| Minimum known alive | distinct marked animals seen (Petersen: M + C - R). A lower limit below it is raised to it. Upper limits are never capped. |
| Planner | for C = 1, 2, ...: R_exp = M x C / N; stop at the first C where the Chapman normal half-width / N is within the target |

## Which estimator to use

Use Chapman, not Lincoln-Petersen, for two sessions: Lincoln-Petersen is biased high when R is small. Use Schnabel for three or more sessions.

## CI methods

`auto` uses exact Poisson limits on the recapture count when R < 50 and the normal approximation when R >= 50. Force either with `--ci`. The normal quantile z comes from `statistics.NormalDist().inv_cdf`, rounded to three places (1.960 at 95%). This matches the printed table value; the unrounded value 1.959964 moves the Schnabel upper limit of `samples/schnabel.csv` from 453.453 to 453.450 and changes its one-decimal print.

## Checks

| ID | Severity | Meaning |
|---|---|---|
| MRC001 | error | R > C, or R > M (more recaptures than marked animals at large) |
| MRC002 | error | negative or non-integer count, or a missing column |
| MRC003 | error | fewer than 2 sessions (petersen) or 3 sessions (schnabel) |
| MRC004 | warning | R = 0; the Petersen estimate and the upper limit are n/a |
| MRC005 | warning | R < 7; Chapman bias is not negligible (Robson-Regier rule of thumb) |
| MRC006 | error | history length differs between rows, or a character other than 0/1 |
| MRC007 | error | duplicate `animal_id` |
| MRC008 | error | animal seen after its `removed` session |
| MRC009 | warning | released_marked > caught |
| MRC010 | info | Schnabel per-session estimates trend by more than 50% (closure doubt; a hint only) |
| MRC020 | info | lower limit raised to minimum known alive |

For `check`, MRC004 and MRC005 use the total R over all sessions.

## Sample output

```
$ python -m mark_recapture petersen --counts samples/petersen.csv
Lincoln-Petersen N = 480.0  (M = 120, C = 100, R = 25)
Chapman N = 469.0  95% CI 321.4 .. 710.4 (poisson, R = 25)  min known alive 195
Variance = 4770.7  SE = 69.1

$ python -m mark_recapture schnabel --counts samples/schnabel.csv
session    C_t   R_t    M_t  C_t x M_t
S1          40     0      0          0
S2          45     6     40       1800
S3          50    12     79       3950
S4          42    14    117       4914
S5          48    20    145       6960
Raw S / R = 338.9  (S = 17624, R = 52)
Schnabel N = 332.5  95% CI 262.5 .. 453.5 (normal, R = 52)
Minimum known alive 173
```

## Assumptions you must meet

- The population is closed: no births, deaths, immigration, or emigration between sessions.
- Marks are not lost and are read correctly.
- Every animal has the same chance of capture in each session.
- Marking does not change an animal's behavior or survival.

The tool cannot test most of these. MRC010 only hints at a closure problem.

## Design notes

- The "+1" Schnabel form is the default because it has less bias at small R. The raw form is printed beside it.
- Normal Schnabel limits are taken on R, which equals the normal approximation on 1/N.
- Normal limits, not t limits. Poisson limits are exact for the recapture count.
- The minimum-known-alive clamp raises a lower limit that falls below the animals already seen. It is flagged MRC020.
- Numbers stay floating point inside; one decimal is used only when printing. JSON keeps full precision.
- With R = 0 the Petersen estimate and limits print `n/a`.
- `samples/history.csv` lists only animals caught at least once, numbered in order. The 300-animal simulation (true N = 300, capture probability 0.15, five sessions, seed 14) is thinned this way.

## Limits

No open-population models (Jolly-Seber), no Schumacher-Eschmeyer regression, no heterogeneity models, no Bayesian methods, no spatial models, no plots, no t limits. For history files with `--first` and `--second`, an animal marked before the window counts as unmarked inside it.

## References

- Chapman, D. G. (1951). Some properties of the hypergeometric distribution with applications to zoological sample censuses. Univ. California Publ. Statistics 1:131-160.
- Seber, G. A. F. (1982). The Estimation of Animal Abundance and Related Parameters, 2nd ed. Griffin. Variance first given in Seber, Biometrika 1970.
- Schnabel, Z. E. (1938). The estimation of the total fish population of a lake. American Mathematical Monthly 45:348-352.
- Krebs, C. J. Ecological Methodology, chapter 2 (author's online revision, 2021, zoology.ubc.ca).
- Robson, D. S. and Regier, H. A. (1964). Sample size in Petersen mark-recapture experiments. Trans. American Fisheries Society 93:215-226.

All data is synthetic.

## License

MIT, see `LICENSE`.
