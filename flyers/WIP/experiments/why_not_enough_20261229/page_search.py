"""Runs the search of the page itself (viewer/graph/maker.js) for a graph, without a window: page_search.py http://127.0.0.1:PORT TIMING SECONDS. Shows what it found and when, and when it stopped by itself. The page has to be built (`python scripts/build_site.py`) and served."""
import sys
from playwright.sync_api import sync_playwright
url, timing, seconds = sys.argv[1], open(sys.argv[2]).read(), float(sys.argv[3])
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge'); page = browser.new_page(); page.goto(url + '/index.html')
    print(page.evaluate('''async([timing,seconds])=>{
      const {maker}=await import('/graph/maker.js'),from=performance.now(),said=[],at=()=>((performance.now()-from)/1000).toFixed(1);
      return await new Promise(done=>{
        const one=maker({found:f=>said.push(`${at()} s: ${f.weight.toFixed(3)}`),ended:failed=>{said.push(`${at()} s: ${failed?JSON.stringify(failed):'stopped by itself'}`);done(said.join('\\n'));}});
        one.start(timing);setTimeout(()=>{one.finish();said.push(at()+' s: told to stop');done(said.join('\\n'));},1000*seconds);
      });}''', [timing, seconds])); browser.close()
