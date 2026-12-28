cd "$(dirname "$0")"; export EXE=gc-tube.exe
bash exact.sh 1010100000 "8 9" 600 6 --tube --turns
for p in 2 1 0 3; do bash exact.sh 101010100000 "10 11" 900 6 --tube --turns --pulls $p; done
