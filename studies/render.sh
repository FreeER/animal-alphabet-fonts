#!/bin/bash
# usage: render.sh TAG  -> renders/TAG-{fox,cat}-{1,2}.png (A-M, N-Z; rows of about seven letters)
cd "$(dirname "$0")"
PY=../.venv/bin/python
TAG=$1
for a in fox cat; do
  for h in 1 2; do
    L=ABCDEFGHIJKLM; [ $h = 2 ] && L=NOPQRSTUVWXYZ
    ( $PY rig.py $a $L --detail > renders/$TAG-$a-$h.svg && rsvg-convert -z 1.6 renders/$TAG-$a-$h.svg -o renders/$TAG-$a-$h.png && echo done $a $h ) &
  done
done
wait
