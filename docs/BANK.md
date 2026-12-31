# The bank

## Bank speeds, filters, and updating the catalogue

The bank popup includes search, speed/block-count sorting, browser-generated
previews, and a best-speed-per-push-limit chart. Click a bar to open a fastest
flyer at that limit **among the current filter matches**; equal speeds are picked
randomly without touching simulation RNG. Browsing temporarily holds playback;
closing the popup resumes it, while opening a new flyer starts paused.
The default **At frontier** filter is applied after search, category, and
push-limit filters. It keeps limits beating the best lower-limit speed by more
than 0.002 bps, plus faster flyers at exactly one higher limit; for each kept
limit it shows every flyer within 0.005 bps of that limit's best speed.

Category tags are recomputed from the actual `.flyer` blocks during each site
build, not inferred from folder names. Selected tags must all match:

- **Pushing-only:** at least one piston, and every piston faces +X (sticky or normal).
- **Pulling-only:** at least one piston, and every piston is sticky and faces −X.
- **Observer-only:** no redstone blocks or rods. This can overlap either piston category.
- **No observers:** no observer blocks; other power sources are allowed.

Recompute the speed cache after adding/editing flyers or changing the simulator:

```sh
python scripts/update_bank.py
python scripts/build_site.py
```

The updater builds the Rust `fastsim-bank-stats` utility and simulates every
bank flyer for **10,000 ticks** with its saved RNG/phase. It runs on the fast
simulator in [`fastsim/`](../fastsim/README.md), whose behaviour is identical to the
reference engine in `src/sim.rs` (checked tick by tick by its tests). It writes
`flyers/bank/catalogue.json`; commit this cache together with changed flyers.
GitHub Pages uses the cache without running benchmarks at deployment or in the
browser. Speed is minimum occupied X displacement divided by 1,000 simulated
seconds (10 ticks/second), not a short-term peak. Permanent block-kind counts
are compared at the endpoints; this is not an all-seed/conservation-per-tick
robustness audit. Missing, stale, or endpoint-nonconserving measurements show as
**Unmeasured** and are excluded from the chart. Hashes cover both flyer bytes and
Rust source/build configuration. Diagnostic `--ticks` values are supported by
the updater, but only standard 10,000-tick measurements appear in the chart.

## Add a flyer

The bank standard is speed: 80 of 80 cases (5 random states, 16 places along x) lose no block and reach the flyer's distance at 10,000 ticks.
The place along z stays as it is saved: a flyer never moves that way, so one that needs a chunk border there is fine. Pushes may fail.
(exact recurrence is optional extra evidence, `samples --distance D`). To bank a flyer:
`python scripts/bank_add.py FLYER --name NAME [--dry-run]`.
This script and `update_bank.py` also write the table of records in the README again.
