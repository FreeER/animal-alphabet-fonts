#!/bin/bash
# usage: render.sh TAG [creatures] -> renders/TAG-<creature>-{1,2}.png (A-M, N-Z; rows of about seven letters)
#        and renders/TAG-<creature>.png (both halves stacked). creatures: comma list, default fox,cat
cd "$(dirname "$0")"
PY=../.venv/bin/python
TAG=$1
CR=${2:-fox,cat}
for a in ${CR//,/ }; do
  for h in 1 2; do
    L=ABCDEFGHIJKLM; [ $h = 2 ] && L=NOPQRSTUVWXYZ
    ( $PY rig.py $a $L --detail > renders/$TAG-$a-$h.svg && rsvg-convert -z 1.6 renders/$TAG-$a-$h.svg -o renders/$TAG-$a-$h.png && echo done $a $h ) &
  done
done
wait
for a in ${CR//,/ }; do
  magick renders/$TAG-$a-1.png renders/$TAG-$a-2.png -gravity west -background '#eef1f3' -append renders/$TAG-$a.png
done
