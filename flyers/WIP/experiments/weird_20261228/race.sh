# breed.py with the old and the new way to make graphs, from nothing, at the same time: race.sh "SPEEDS" MINUTES JOBS "SEEDS"   (old tools: a worktree in .claude/worktrees/race)
cd "$(dirname "$0")/../../../.."; O=$PWD/flyers/WIP/experiments/weird_20261228/out/race; mkdir -p $O; E=$PWD/target/release/gc-bend.exe
for s in $1; do for k in $4; do
  n=${s/\//_}_$k; python tools/breed.py $E $O/new_$n $2 $3 --speed $s --seed $k > $O/new_$n.txt 2>&1 & python .claude/worktrees/race/tools/breed.py $E $O/old_$n $2 $3 --speed $s --seed $k > $O/old_$n.txt 2>&1; wait
  for w in old new; do echo "$s seed $k $w: $(grep ' left: ' $O/${w}_$n.txt | tail -1 | cut -c1-170)"; done; done; done
