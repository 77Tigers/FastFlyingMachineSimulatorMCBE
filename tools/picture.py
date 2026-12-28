"""Pictures of flyers and graphs as our own page shows them: the blocks of the game, and the graph as it is on the page. Never draw them in another way.

picture.py OUT.png WHAT..   WHAT is one of
  FILE.flyer             a flyer (`--show both` puts its graph next to it, `--show graph` shows only that)
  FILE.t, FILE.json      a graph: a timing file of the builder, or what the page copies ({"arrows":["A>B 3", ..]})
  LOG.jsonl:N            the graph in line N (from 1) of a log of builds
  TITLE=..               any of these with a title of its own; without one a flyer has its name, push limit and speed above it
OUT.webp or OUT.gif: one flyer that flies, in a loop without a seam. Several of them stand next to each other in one picture. OUT.jpg is several times smaller than OUT.png: take that for what goes into git. A graph without a flyer has the loads that the page estimates, with a "?".
From Python: `from picture import pictures; pictures('out.png', ['a.flyer', 'A title=b.flyer'], show='both')`.
It needs `pip install playwright` (and `pillow` for films), Chrome or Edge, and what the page needs (docs/VIEWER.md); the page is made from the files as they are now."""
import argparse, base64, contextlib, functools, html, http.server, io, json, math, os, pathlib, re, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'flyers', 'data')]
FRAME, FLOOR = 75, 16  # about so many ms per picture of a film; the pattern of the floor comes again after so many blocks
TURN, HEIGHT = 125, 28
# Only the flyer and the graph: no buttons, no borders.
BARE = '''.bar,.strip,.settings,#splitter,.graph-note,#chat{display:none!important}.page{grid-template:minmax(0,1fr)/minmax(0,1fr)!important}
.stage[data-shows=both]{grid-template:minmax(0,1fr)/minmax(0,1fr) minmax(0,1fr)!important}.side::after{display:none!important}'''
SHEET = '''body{margin:0}main{display:grid;gap:20px;padding:20px;width:max-content;background:#10161a;color:#dbe5e7;font:15px Inter,system-ui,sans-serif}
figure{margin:0;border:1px solid #26343a;border-radius:8px;overflow:hidden;background:#141c20}img{display:block}
figcaption{padding:11px 16px;font-size:17px;font-weight:650}figcaption span{margin-left:12px;font-size:15px;font-weight:400;color:#8ba0a6}'''


def graph_text(what):
    """The graph in a file or in a line of a log, as the page reads it. Segments have their numbers as names, unless they have names already."""
    path, _, line = what.rpartition(':')
    if line.isdigit() and os.path.isfile(path):
        with open(path, encoding='utf8') as lines:
            said = next((l for i, l in enumerate(lines, 1) if i == int(line)), '')
    else:
        with open(what, encoding='utf8') as file:
            said = file.read()
    record = json.loads(said) if said.lstrip().startswith('{') else {'text': said}
    if record.get('arrows') and isinstance(record['arrows'][0], str):
        return json.dumps({k: record[k] for k in ('segments', 'arrows', 'moves', 'cycle') if k in record})
    text = next((t for t in (record.get('text'), record.get('graph')) if isinstance(t, str) and 'arrow' in t), None)
    if text:
        lines = [l.split() for l in text.splitlines() if l.strip()]
        words = [l[1] for l in lines if l[0] == 'word']
        dots = [l[1:] for l in lines if l[0] == 'dot']
        name = lambda i: i if int(i) < len(words) else f'dot{int(i) - len(words) + 1}'
        arrows = [(l[1], l[2], name(l[3]), l[4] if len(l) > 4 else 1) for l in lines if l[0] == 'arrow']
        lifts = [f'{s}-dot{i}' for i, dot in enumerate(dots, 1) for s in dot]
    else:
        from builds import graph_of
        words, arrows, _, _ = graph_of(record) or sys.exit(f'no graph in {what}')
        arrows, lifts = [(*key, moves) for key, moves in arrows.items()], []
    if not words:
        sys.exit(f'no words in {what}')
    return json.dumps({'arrows': lifts + [f"{s}{'>' if kind == 'push' else '<'}{v} {moves}" for v, kind, s, moves in arrows], 'cycle': len(words[0])})


class Page:
    """The page, without a window. Every picture gets a fresh one, so nothing is left of the one before."""

    def __init__(self):
        try:
            from playwright.sync_api import Error, sync_playwright
        except ImportError:
            sys.exit('pip install playwright')
        from scripts import build_site
        self.site = tempfile.TemporaryDirectory()  # of its own, so that several can run at once
        build_site.DIST = pathlib.Path(self.site.name)
        with contextlib.redirect_stdout(None):
            build_site.main()

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *_):
                pass
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=self.site.name))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.play = sync_playwright().start()
        for channel in ('chrome', 'msedge', None):
            try:
                self.browser = self.play.chromium.launch(channel=channel)
                break
            except Error as error:
                why = error
        else:
            sys.exit(f'no Chrome or Edge: {why}')

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.browser.close()
        self.play.stop()
        self.server.shutdown()
        self.server.server_close()
        self.site.cleanup()

    def still(self, page):
        """Waits until nothing on the page has changed for a second: the flyer has been run and the graph has been arranged."""
        page.evaluate('''() => new Promise(done => {
            let was = '', since = performance.now();
            const look = () => {
                const now = document.querySelector('.bar').innerText + document.querySelector('.stage').innerHTML;
                if (now !== was) { was = now; since = performance.now(); }
                if (performance.now() - since > 1000) done(); else setTimeout(look, 50);
            }; look(); })''')

    def shot(self, what, **how):
        """(PNG, name, facts) of a flyer or a graph."""
        page, name, facts = self.look(what, **how)
        png = page.screenshot()
        page.context.close()
        return png, name, facts

    def film(self, what, out, **how):
        """A flyer that flies, for as many cycles as it takes until the floor looks the same too."""
        from PIL import Image
        page = self.look(what, scale=1, clock=True, **how)[0]
        cycle, bps = float(page.input_value('#cycle') or page.get_attribute('#cycle', 'placeholder')), float(page.text_content('#speed').split()[0])  # 10 redstone ticks per second
        moves = round(cycle * bps / 10)
        cycles = math.lcm(moves, FLOOR) // moves
        page.evaluate("document.getElementById('play').click()")
        page.clock.run_for(3000)  # until the camera follows evenly
        page.evaluate('([turn, height]) => lookAtFlyer(turn, height, .86)', [how.get('turn', TURN), how.get('height', HEIGHT)])
        frames = []
        long = round(cycle * cycles * 100)
        frame = long / round(long / FRAME)
        for k in range(round(long / frame)):
            page.clock.run_for(round((k + 1) * frame) - round(k * frame))
            frames.append(Image.open(io.BytesIO(page.screenshot())).convert('RGB'))
        page.context.close()
        more = {'quality': 35, 'method': 6} if out.endswith('.webp') else {}
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=round(frame), loop=0, **more)

    def look(self, what, show='flyer', turn=TURN, height=HEIGHT, tick=0, size=(900, 640), layout='seen', heaviest=False, floor=True, scale=1.5, clock=False):
        """(the page with nothing but this flyer or graph, name, facts)."""
        flyer = what.endswith('.flyer')
        context = self.browser.new_context(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=scale)
        show = show if flyer else 'graph'
        page, wrong = context.new_page(), []
        if clock:
            page.clock.install()
        page.on('pageerror', lambda error: wrong.append(str(error)))
        page.goto(f'http://127.0.0.1:{self.server.server_port}/')
        page.wait_for_function("!document.querySelector('#export').disabled && document.querySelector('#bank-summary').textContent")
        set_ = lambda name, on: page.evaluate('([name, on]) => { const box = document.getElementById(name); if (box.checked !== on) box.click(); }', [name, on])
        click = lambda name: page.evaluate('name => document.getElementById(name).click()', name)
        set_('show-limit', heaviest)
        set_('show-floor', floor)
        set_('auto-tidy', True)
        page.evaluate("how => { const box = document.getElementById('layout'); box.value = how; box.onchange(); }", layout)
        if flyer:
            page.set_input_files('#file', what)
        else:
            text = graph_text(what)
            set_('build', False)
            click('mode-edit')
            click('shows-graph')
            self.still(page)  # the graph of the flyer that the page starts with has to be there before it can go
            page.mouse.click(5, size[1] // 2)
            page.keyboard.press('Control+a')
            page.keyboard.press('Delete')
            page.evaluate("text => { const data = new DataTransfer(); data.setData('text/plain', text); document.dispatchEvent(new ClipboardEvent('paste', { clipboardData: data })); }", text)
            page.keyboard.press('Escape')
            page.mouse.move(0, 0)
            names = {name for arrow in json.loads(text)['arrows'] for name in re.findall(r'\w+', arrow)[:2]}
            on_board = set(page.locator('#board .name').all_text_contents())
            if missing := {name for name in names if not name.startswith('dot')} ^ on_board:
                sys.exit(f"{what}: the page does not take this graph ({page.text_content('#graph-note') or sorted(missing)})")
        page.add_style_tag(content=BARE)
        click(f'shows-{show}')
        self.still(page)
        for _ in range(tick):
            click('step')
        if show != 'graph':
            page.evaluate('([turn, height]) => lookAtFlyer(turn, height)', [turn, height])
            self.still(page)
        said = page.evaluate("Object.fromEntries(['run-title', 'pl', 'speed', 'status'].map(name => [name, document.getElementById(name).textContent.trim()]))")
        limit, name = page.input_value('#push-limit'), os.path.splitext(os.path.basename(what))[0].replace('_', ' ')
        if wrong or page.locator('#status.error').count():
            sys.exit(f"{what}: {'; '.join(wrong) or said['status']}")
        return page, name, ' · '.join(x for x in (f"PL {said['pl'] or limit}", said['speed']) if x)

    def sheet(self, shots, out, size, columns):
        """All shots with their titles in one picture."""
        page = self.browser.new_page(device_scale_factor=1.5)
        cells = ''.join(f'<figure><figcaption>{html.escape(name)}<span>{html.escape(facts)}</span></figcaption><img width={size[0]} height={size[1]} src="data:image/png;base64,{base64.b64encode(png).decode()}"></figure>' for png, name, facts in shots)
        page.set_content(f'<!doctype html><style>{SHEET}main{{grid-template-columns:repeat({columns},max-content)}}</style><main>{cells}</main>')
        page.locator('main').screenshot(path=out, **({'quality': 90} if out.endswith('.jpg') else {}))
        page.close()


def pictures(out, whats, show='flyer', size=(900, 640), columns=None, **how):
    with Page() as page:
        if out.endswith(('.gif', '.webp')):
            if len(whats) > 1 or not whats[0].endswith('.flyer'):
                sys.exit('one flyer at a time can fly')
            size = (size[0] * (2 if show == 'both' else 1), size[1])
            return page.film(whats[0], out, show=show, size=size, **how)
        shots, wide = [], show == 'both'
        size = (size[0] * (2 if wide else 1), size[1])  # a graph alone in such a picture gets both halves
        for what in whats:
            title, equals, file = what.rpartition('=')
            png, name, facts = page.shot(file, show=show, size=size, **how)
            shots.append((png, title if equals else name, facts))
        page.sheet(shots, out, size, columns or (1 if wide else math.ceil(math.sqrt(len(shots)))))


if __name__ == '__main__':
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument('out')
    ask.add_argument('what', nargs='+')
    ask.add_argument('--show', choices=('flyer', 'both', 'graph'), default='flyer')
    ask.add_argument('--turn', type=float, default=TURN, help='where the camera is, in degrees around the flyer: 0 behind it, 90 on its right, 180 in front (125)')
    ask.add_argument('--height', type=float, default=HEIGHT, help='degrees that the camera looks down (28)')
    ask.add_argument('--tick', type=int, default=0, help='play so many ticks first')
    ask.add_argument('--layout', choices=('seen', 'up', 'back', 'circle'), default='seen', help='how the graph is arranged: as the camera sees the flyer, back to front upwards or to the right, or its main ring as a circle')
    ask.add_argument('--heaviest', action='store_true', help='mark the segments with the highest load')
    ask.add_argument('--no-floor', dest='floor', action='store_false')
    ask.add_argument('--columns', type=int)
    ask.add_argument('--size', type=lambda s: tuple(map(int, s.split('x'))), default=(900, 640), help='of one flyer or graph (900x640)')
    given = vars(ask.parse_args())
    pictures(given.pop('out'), given.pop('what'), **given)
