# runs.sh SECONDS JOBS NAME:HUB ..   hood.py with TOTAL=12 from the log out/tmp.jsonl (that of out/l3), each in out/NAME; goes on if it exists
s=$1; j=$2; shift 2
for n in "$@"; do d=out/${n%%:*}; mkdir -p $d; [ -f $d/log.jsonl ] || cp ${START:-out/tmp.jsonl} $d/log.jsonl
  (HUB=${n##*:} TOTAL=${TOTAL:-12} BEND=${BEND:-2} LEN=3 JOBS=$j CUT=5.5 FROM=${FROM:-.6} timeout 177 python hood.py $d $s > $d/last.txt 2>&1) & done; wait
for n in "$@"; do d=out/${n%%:*}; echo "$d $(head -1 $d/last.txt)"; grep -hA1 class $d/last.txt | grep rung | cut -c1-125; done; date
