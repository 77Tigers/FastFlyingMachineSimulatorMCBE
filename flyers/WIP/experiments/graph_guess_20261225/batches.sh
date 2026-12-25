# lighten.py on many starts, some at a time: batches.sh OUT SECONDS SIZE START..
o=$1; s=$2; k=$3; shift 3; i=0
while [ $# -gt 0 ]; do i=$((i+1)); a=("${@:1:$k}"); python lighten.py $o$i $s "${a[@]}"; shift $k 2>/dev/null || break; done
