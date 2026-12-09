#!/bin/bash
# XS sweep on tight rot90 layouts (CHAIN=chainF4L3r.json): pipe90x per (layout, XS); every python run < 5 s
export CHAIN=chainF4L3r.json
for i in "$@"; do for a in -1 0 1; do for b in -2 -1 0 1; do
  SFX=t bash pipe90x.sh $i 0,$a,$b
done; done; done
