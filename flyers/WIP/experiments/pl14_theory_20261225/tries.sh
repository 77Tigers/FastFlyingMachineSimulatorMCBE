F=../../../bank/pl15/loop_of_3_two_at_15.flyer
python assemble.py $F - 4/5/3/2/0 out/t1.json 5p:1 --below 1 --seconds 240 --time 30 --near 1 --jobs 2 --width 1
python assemble.py $F - 4/3/5/2/0 out/t2.json 5p:1 --below 1 --seconds 240 --time 30 --near 1 --jobs 2 --width 1
python assemble.py $F - 4/5/3/2/0 out/t3.json 5p:2 --below 1 --seconds 240 --time 30 --near 1 --jobs 2 --width 1
python assemble.py $F - 4/3/5/2/0 out/t4.json 5p:2 --below 1 --seconds 240 --time 30 --near 1 --jobs 2 --width 1
