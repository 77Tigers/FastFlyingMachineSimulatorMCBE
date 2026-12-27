# explore_many.sh NAME FLYER SECONDS SEEDS JOBS [OPTION..]: the explorer (blocks stay, the graph changes a little at a time) from one flyer with many seeds -> out/explore/NAME_SEED.flyer, sorted with `close` into out/explore/NAME.log
cd "$(dirname "$0")"; X=../../../../target/release/graph-construct.exe; n=$1; f=$2; t=$3; s=$4; j=$5; shift 5
seq 1 $s | xargs -P $j -I{} sh -c "$X explore $f $t {} out/explore/${n}_{}.flyer $* > out/explore/${n}_{}.txt 2>&1"
$X close out/explore/${n}_*.flyer | sort -t' ' -k2,2n -k4,4n | cut -c1-190 > out/explore/$n.log; echo done >> out/explore/$n.log
