# one after the other; every log can be gone on with
F=../../../bank/pl15/loop_of_3_two_at_15.flyer
python split.py $F 3,4,5 logs/core345_near0_x1.log 5p:1 --seconds 1500 --time 25 --parallel 2 --found out/found_x1.json
python split.py $F 3,4,5 logs/core345_near0_x0.log --seconds 1500 --time 25 --parallel 2 --found out/found_x0.json
