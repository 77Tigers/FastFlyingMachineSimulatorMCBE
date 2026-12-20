# The builder accepts more (2026-12-20, branch builder-accepts)

The user's plan (GO 2026-12-20): glue by recolouring (slime where there is a choice), no unnecessary rejections or failures (the bank is the source of
truth), no arbitrary limits anywhere ("EVER"), longer cycles, every bank flyer read, the timing search and estimate in Rust only, then speed, an explorer
prototype, glass/terracotta and clippy. Scratch scripts are in `target/knot/` (git-ignored); what is worth keeping is described here.

## What changed

- **Glue by recolouring:** which segments are slime and which honey follows from which would stick to each other, worked out again after every
  change; slime where there is a choice. 92 bank flyers recoloured all fly; slime 53% to 70%.
- **No limits:** any number of segments, any board size, any cycle length, any glue per segment; every way a piston can be carried counts (there was a cut at
  100 ways per move and no sharing of moves from 9 moves on); pistons that take turns are put together one by one with no cut at 400 combinations. In
  explorer mode any segment may bring pistons to any other (the closest are more likely: weight 1/(1+distance)^3), where it used to be the 4 closest.
- **Every bank flyer is read and accepted** (177 of 177, checked again with the final version): mv4 (pistons that go along by chance), glass, smooth stone, glazed terracotta, pistons that move
  several segments, power through other segments. `graph-construct read FILE` says what the builder cannot go on from.
- **Timing search and estimate only in Rust** (they were in JS too, for the page): the page uses the wasm.
- **Speed:** a piston's place is priced block by block (a few dozen distinct blocks), not set of glue by set (up to 10,000 per insert); spots that
  need the same are priced once; clashes only look at what is close. The builder gives exactly the same flyers as before (31 fixed builds, same
  bytes), and large graphs are as fast as before the limits went (race of torus24, torus_flip5, nk_lat_n5, 8 seeds: 3.20 s before, 3.17 s after).
- **Explorer mode keeps the rt and pushes** of its flyer (user, 2026-12-20: people change those themselves). It used to double or shorten cycles
  now and then, and one such plan could stop all 8 builders for 9 s. Without it: mean PL 15.6 instead of 16.2 (5 starts, 3 seeds, 8 s each).
- **Glass (experiment):** where a redstone block in front of a piston would power something it should not, glass may be used. Used rarely (3 of 31
  test builds, one block each); mean PL 18.18 with it, 18.26 without (28 graphs, 4 seeds): within the noise. Whether it stays is for the user.

- **Clippy:** `all` and `pedantic` on for `tools/` (no warnings); the lints that stay off are listed in `tools/Cargo.toml`, each with its reason
  (mostly casts on small numbers, and the dense style of the search code). The simulators (`src/`, `fastsim/`) are not touched (user). The builder
  gives the same 31 test flyers byte for byte. One clippy suggestion was wrong (it dropped brackets in `ways.rs`: `a && b && (c || d)` became
  `a && b && c || d`); the estimate tests caught it.
- **`tools/graph_suggest.mjs` works again:** it read arrows from the timing, which now has moves only, and did not pass the estimate on.

## Tried and not kept

- Longer rows of redstone blocks in front of a piston always, not only when no shorter row works: no gain (18.26).
- **Relief prototype** (`graph-construct explore --relief`, command line only): edits that take work off the heaviest segments, a few dozen steps each.
  Same starts and time as the usual explorer mode, 3 seeds: mean PL 16.0 to 16.3 against 15.6, also with "how easily a segment can be relieved"
  counted. It stays as a prototype; to be removed when suggestions and explorer mode share one list of edits (later, with the user).
- Terracotta as a block in front of or behind a piston: it does not stick to its own segment's glue either, so it would stay behind. It only works
  as in the bank: pushed along in front of an observer.

## Chains (user, 2026-12-20)

A chain: each segment pushes the next one m-1 times and is pulled back once by it. In the bank 72 of 164 flyers have links, 45 have chains of 3
or more, the longest 16 segments; none from 3.89 bps up (those are almost all N_k rings). The bank chains are perfectly regular in time (each next
word is the previous one some ticks later, 4 rt in light_screw_19) but not in shape (no two links have the same glue).

- **By estimate**, for each bank flyer: (A) a link without a new segment, (B) a helper, (C) a new link at the end. From 3.75 bps up only wave7
  (C: 25 to 24) and observer_only 3.75 (A or C: 31 to 29) get lower; below that C lowers 28 of 125, A 13, B 15. As the user expected, a link pays
  one pull and costs more the faster the flyer.
- **Built** (2 seeds): with a link lower than the flyer's own graph built the same way for tm_smol_back1 (13 to 12), back11x (13 to 12) and
  exclusive_roles (14 to 13); no records (110 built variants checked against the bank).
- **Explorer mode: edit "link"** (a segment whose word is that of a pushed segment some ticks later, glue next to it). Mean PL 15.8 against 15.6
  without it (within the noise), but it found the record below.
- **Suggestion "link"** (the page and `tools/graph_suggest.mjs`): estimate lower for 16 of 16 bank flyers (by 21) with it, 15 of 16 (by 20) without.
- **Record:** 2.5 bps at PL6 with 7 segments (bank `flyers/bank/pl6/seven_segments_2p5.flyer`, was PL7), explorer mode from hexagon_25, seed 3.
- **A chain as one piece in the builder: not done.** The builder already builds long-chain bank flyers from their own timing at or near the bank PL
  (light_screw 16 = bank, free_arrows 12 vs 11, nineteen 12 vs 11, rigid_chain_capped 7 vs 9), and the bank links have no common shape to copy.

## Not fixed (for the user)

- tm_7pl, opus_cool and mirrored_chains_shared_mwmw are read and accepted, but cannot be rebuilt from their graph: one stroke moves two segments.
- mv4 is read and accepted, but cannot be rebuilt: whether a piston goes along depends on the update order, and the builder does not make pistons
  that work both ways (left out for now, user 2026-12-20).
- ab_push_pull_7body and 9body need power through glazed terracotta to be continued from.
- Very long cycles with words that hardly move can take long to estimate (over 40 s for an artificial one); no bank flyer is like that.
