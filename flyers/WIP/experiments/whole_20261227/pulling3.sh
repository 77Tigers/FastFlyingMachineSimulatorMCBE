# pulling3.sh EXE PL SECONDS PARALLEL: the pulled chain (1 and 2 places in front) with TWO shapes that take turns -> out/pulling_three.log
cd "$(dirname "$0")"
python ../../../../tools/chain_floor.py 2 8 --exe $1 --unit "0 2 | 1<0:1 2<0:1 2<1:1 3<1:1" --lag 4 --copies 6 --pl $2 --box 4 4 --time $3 --parallel $4 --jobs 1 --steps=-1,0,1,2 --turns same,half --shifts 0,1,2 --out out/pull_two_shapes_$2.txt >> out/pulling_three.log 2>&1
echo "PL $2 done" >> out/pulling_three.log
