cd "$(dirname "$0")"
bash exact.sh "3 10" "9 10 11" 400 7 --pulls 3
bash exact.sh "4 12" "10 11" 500 7 --pulls 2
bash exact.sh "4 12" "10 11" 500 7 --pulls 3
bash exact.sh "4 12" "10 11 12" 500 7 --pulls 4
bash exact.sh "5 14" "10 11 12" 500 7
