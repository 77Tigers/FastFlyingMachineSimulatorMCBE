# lab-rank: how the builder compares and prices (2026-12-25)

Part 2 of the review, items 1 to 5. Base: `lab-round3`.

## Measuring

- `rank_tools/many.py`: whole builds with several settings, compared per graph with the base. `rank_tools/factors.py`: every build gets random levels of all settings at once, and a least squares fit says what each level does.
  So every build counts for every question; with 100 builds the error per setting is about 0.1 blocks per segment.
- Two builds with the same seed have nothing in common after the first choice that comes out differently, so pairing by seed gains nothing. The error is counted without it.
- `rank_tools/trial.patch`: the switches of the trials (variable `LAB`), against `lab-round3`. Not for merging.

## Counted

- Item 1: in rounds 2 to 7 nearly always at least one flyer of the half that is dropped is lighter (same measure for all) than one of the half that stays: 1 to 3 of 4 in five_segments, 1 to 2 of 2 in loop_of_3.


## Measured (read by the main session at 13:15, after the usage limit ended this agent)

Every build with random levels of all settings (`factors.py show`); weight against the first level. The three sets had different settings, so do not add them up blindly.

```
317 builds, 138 of the core
rank=1       weight +0.033 +- 0.064  time x0.992  adj +0.023 +- 0.070  above 14: +0.43 +- 0.33
rank=3       weight +0.021 +- 0.067  time x1.008  adj +0.040 +- 0.073  above 14: -0.17 +- 0.34
full=0.1     weight -0.021 +- 0.075  time x0.979  adj -0.045 +- 0.082  above 14: +0.17 +- 0.37
full=0.3     weight -0.050 +- 0.075  time x0.951  adj -0.099 +- 0.081  above 14: -0.23 +- 0.38
full=1       weight -0.033 +- 0.077  time x0.839  adj -0.219 +- 0.084  above 14: -0.02 +- 0.39
some=1       weight +0.051 +- 0.055  time x1.007  adj +0.057 +- 0.060  above 14: -0.04 +- 0.28
redo=8       weight +0.047 +- 0.056  time x0.995  adj +0.032 +- 0.061  above 14: +0.17 +- 0.28
every=1      weight -0.103 +- 0.054  time x1.325  adj +0.234 +- 0.059  above 14: -0.39 +- 0.28
noise=0      weight +0.023 +- 0.066  time x0.988  adj -0.002 +- 0.071  above 14: -0.01 +- 0.33
noise=0.3    weight +0.124 +- 0.064  time x0.993  adj +0.109 +- 0.070  above 14: +0.05 +- 0.32
joint=2      weight +0.064 +- 0.055  time x1.001  adj +0.068 +- 0.060  above 14: +0.46 +- 0.28
tries=3      weight -0.000 +- 0.068  time x0.963  adj -0.049 +- 0.074  above 14: -0.26 +- 0.34
tries=6      weight -0.063 +- 0.066  time x1.096  adj +0.052 +- 0.072  above 14: +0.19 +- 0.34
```
```
390 builds, 169 of the core
rank=1       weight -0.130 +- 0.056  time x0.991  adj -0.143 +- 0.062  above 14: -0.80 +- 0.35
rank=3       weight -0.033 +- 0.057  time x0.989  adj -0.044 +- 0.063  above 14: -0.19 +- 0.36
full=0.5     weight +0.045 +- 0.056  time x0.944  adj -0.030 +- 0.063  above 14: +0.23 +- 0.37
full=1       weight +0.111 +- 0.055  time x0.853  adj -0.072 +- 0.061  above 14: +1.01 +- 0.34
some=1       weight -0.042 +- 0.046  time x0.984  adj -0.059 +- 0.052  above 14: -0.11 +- 0.29
redo=8       weight +0.018 +- 0.047  time x0.994  adj -0.002 +- 0.052  above 14: +0.13 +- 0.30
tidy=1       weight -0.055 +- 0.046  time x1.034  adj -0.035 +- 0.052  above 14: +0.01 +- 0.30
joint=2      weight -0.063 +- 0.046  time x0.995  adj -0.064 +- 0.051  above 14: +0.00 +- 0.29
tries=3      weight -0.008 +- 0.046  time x0.973  adj -0.040 +- 0.051  above 14: -0.16 +- 0.30
```
```
289 builds, 132 of the core
rank=1       weight -0.062 +- 0.032  time x0.998  adj -0.070 +- 0.044  above 14: -0.32 +- 0.33
rank=4       weight -0.092 +- 0.035  time x0.999  adj -0.086 +- 0.047  above 14: -0.03 +- 0.31
some=1       weight -0.008 +- 0.027  time x0.997  adj -0.002 +- 0.038  above 14: -0.38 +- 0.26
tidy=1       weight -0.038 +- 0.027  time x1.051  adj -0.037 +- 0.037  above 14: -0.16 +- 0.27
joint=0      weight +0.034 +- 0.036  time x1.020  adj +0.065 +- 0.051  above 14: +0.20 +- 0.36
joint=2      weight -0.003 +- 0.032  time x1.000  adj -0.007 +- 0.043  above 14: -0.12 +- 0.30
press=0      weight -0.116 +- 0.037  time x0.918  adj -0.241 +- 0.051  above 14: +0.67 +- 0.41
press=7      weight -0.006 +- 0.044  time x0.966  adj -0.052 +- 0.060  above 14: -0.21 +- 0.39
press=20     weight +0.046 +- 0.038  time x1.015  adj +0.072 +- 0.052  above 14: +0.21 +- 0.36
g0=1.25      weight +0.022 +- 0.034  time x1.053  adj +0.096 +- 0.046  above 14: -0.10 +- 0.31
g0=1.6       weight +0.028 +- 0.033  time x0.975  adj +0.020 +- 0.046  above 14: -0.16 +- 0.33
g1=1.45      weight +0.024 +- 0.034  time x1.015  adj +0.054 +- 0.046  above 14: -0.11 +- 0.32
g1=1.8       weight +0.046 +- 0.033  time x0.967  adj -0.016 +- 0.045  above 14: +0.05 +- 0.32
heat=0.5     weight -0.060 +- 0.028  time x0.927  adj -0.167 +- 0.038  above 14: -0.05 +- 0.27
```

`rank` = the order of the flyers after a round (1: by the price without press, 3: and `heaviest` goes with the flyer, 4: by the best flyer of each builder). `heat` = times the usual one. `full` = every tick counts, not only the fullest (1: only so). `press` = 13 usually.

**Written cleanly (rank 4) and tested on 24 graphs, 12 of them hidden, 10 seeds, 4000 steps, against builder-lab: +0.006 +- 0.053, x0.999. With half the heat besides: +0.010 +- 0.049, x0.965.** So the wrong order is real (item 1 of the review), but it costs nothing that can
be measured, and neither goes in. The clean patch is `rank_tools/rank.patch`.
