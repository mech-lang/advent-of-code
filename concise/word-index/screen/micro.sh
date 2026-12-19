set -eu
sed -e 's/_memcpy/_trialcpy/g' -e 's/_memset/_trialset/g' -e 's/_bzero/_trialzero/g' "$1.s" > "$1-test.s"
/usr/bin/cc -O3 -fno-builtin copycheck.c "$1-test.s" -o "$1-check"
SPEED=1 "./$1-check" > "$1-micro.csv"
