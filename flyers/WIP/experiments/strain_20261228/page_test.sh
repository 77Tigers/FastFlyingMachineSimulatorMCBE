# the suggestions of the page, old order (out/suggest_old.js) against new (out/suggest_new.js), built from the flyers
cd "$(dirname "$0")/../../../.."; X=flyers/WIP/experiments/strain_20261228
for w in old new; do cp $X/out/suggest_$w.js viewer/graph/suggest.js; node tools/graph_suggest.mjs --test $(cat $X/out/some.txt) --quick --verify 3 --jobs 7 2>/dev/null > $X/out/page_$w.txt; done; cp $X/out/suggest_new.js viewer/graph/suggest.js; echo done
