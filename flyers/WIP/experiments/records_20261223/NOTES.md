# Records: 3 bps below PL11, 3.33 bps below PL15 (from 2026-12-23)

Ruben's idea: search for the lowest PL plus a score that smooths things out.

## Scores
L_s(t): blocks that segment s moves in its move t = 1..m. P: the target PL.

- **S = yᵀKx** (`score.py`): y_s = Σ_t (2^max(0, L_s(t)−P) − 1) what is too much, x_s = (1/m) Σ_t 2^(L_s(t)−P) how full a segment is,
  K = (1−ρ)(I−ρW)⁻¹ with W the random walk on the carry graph and ρ = ½. S = 0 exactly if PL ≤ P. `grow.py` ranks its flyers with it.
- **Pressure** (`press.py`): the price of segment s is g^(L_s + w_s). w_s rises while the segment is above P and slowly falls back otherwise,
  like the multipliers of a constrained problem.

## Found, 3 bps (record PL11, `pl11/nineteen_segments_3bps`)
- All flyers near PL10 have one segment at 11: the tail, that is only pulled, with [8, 10, 11] in its three moves.
- S found flyers in which two of the three segments beside the tail have room, but S stays at 0.936: that room does not help. 208 tries, no PL10.
- **The tail can be at 10, and at 9**: `832_110` with 2 to 5 blocks of pressure on it. Then others get 11: with fixed arrows 5 to 6 of them in the
  PL11 results, with free arrows 3 at the least so far. So the tail alone is not what stops PL10.
- Did not help: steeper prices, more heat, the tail's work over two tails (PL13), odd start ticks.

## Found, 3.33 bps (record PL15)
- `grow.py`: one segment at 16, mean 11.90 with 20 segments. So the mean leaves much room, the heaviest segment not.

## How the pressure was tried
The builder with one more line in `weights` (`price.rs`): `own[s] += w_s`, read from the environment as `EXTRA=s:w,..`. Not in the repo's builder.
