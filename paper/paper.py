"""The paper as a tree of plans and finished texts, and what its two writers say about it.

    python paper/paper.py                 the page to read, edit and comment on, at http://127.0.0.1:8770
    python paper/paper.py inbox           what the author did since Claude's last round
    python paper/paper.py grow FILE       put new or changed nodes in (format: `read_batch`)
    python paper/paper.py reply T12 TEXT  answer in a thread
    python paper/paper.py close T12 ..    threads that are dealt with
    python paper/paper.py cut ID ..       take nodes out, with all below them
    python paper/paper.py check           what the rules of paper/README.md object to
    python paper/paper.py finish TEXT     end the round: it is the author's turn, TEXT says what is new
    python paper/paper.py wait            returns when the author clicks "Send to Claude"

paper/outline.txt has the order, paper/text/ID.md one file per node, paper/talk.json the threads, paper/state.json who saw and wrote what."""
import contextlib, difflib, hashlib, http.server, json, os, re, subprocess, sys, time, urllib.parse, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 8770
NAME = r"[a-z0-9]+(-[a-z0-9]+)*"
LIMITS = {"plan": 60, "leaf": 200}
FIGURES = ("flyer", "steps", "strip", "plan")
ASKS = {"question": "??", "pushback": "!!", "check": "~~"}  # what Claude can leave on a node, and how a batch says so
WORN = ("delve", "crucial", "it's worth noting", "it is worth noting", "seamless", "leverage", "robust", "in essence", "game-changer", "fascinating", "elegant", "not just", "simply put", "at its core")


class Refused(Exception):
    """Something that cannot be done, with a reason for whoever asked."""


def patiently(act):
    """Windows refuses to touch a file that another program has open for a moment, and what is being saved is not all there yet: then try again."""
    for attempt in range(100):
        try:
            return act()
        except OSError:
            if attempt == 99:
                raise
            time.sleep(0.02)


def write(path, text):
    """Nobody ever reads half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{os.getpid()}.part")
    patiently(lambda: part.write_text(text, encoding="utf-8", newline="\n"))
    patiently(lambda: os.replace(part, path))


class Paper:
    def __init__(self, folder=ROOT / "paper"):
        self.folder = Path(folder)
        patiently(self.load)

    def load(self):
        read = lambda name, otherwise: json.loads((self.folder / name).read_text(encoding="utf-8")) if (self.folder / name).exists() else otherwise
        outline = self.folder / "outline.txt"
        self.order = []  # (id, depth)
        for line in outline.read_text(encoding="utf-8").splitlines() if outline.exists() else ():
            if line.strip():
                self.order.append((line.strip(), (len(line) - len(line.lstrip())) // 2))
        self.nodes = {name: self.read_node(name) for name, _ in self.order}
        self.talk = read("talk.json", [])
        self.state = {"round": 0, "turn": "claude", "note": "", "mine": {}, "seen": {}, "removed": {}, "order": []} | read("state.json", {})

    def read_node(self, name):
        path = self.folder / "text" / f"{name}.md"
        head, _, text = path.read_text(encoding="utf-8").partition("\n\n")
        fields = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
        return {"title": fields.get("title", ""), "kind": fields.get("kind", "plan"), "introduces": fields.get("introduces", ""), "long": fields.get("long", ""), "text": text.strip()}

    def save(self):
        for name, node in self.nodes.items():
            head = "".join(f"{key}: {node[key]}\n" for key in ("title", "kind", "introduces", "long") if node.get(key))
            text = f"{head}\n{node['text']}\n"
            path = self.folder / "text" / f"{name}.md"
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                write(path, text)
        for path in (self.folder / "text").glob("*.md"):
            if path.stem not in self.nodes:
                patiently(lambda path=path: path.unlink(missing_ok=True))
        write(self.folder / "outline.txt", "".join(f"{'  ' * depth}{name}\n" for name, depth in self.order))
        write(self.folder / "talk.json", json.dumps(self.talk, indent=1, ensure_ascii=False) + "\n")
        write(self.folder / "state.json", json.dumps(self.state, indent=1, ensure_ascii=False) + "\n")

    @contextlib.contextmanager
    def changing(self):
        """Only one program at a time changes the paper, and always from what is on disk."""
        lock = self.folder / ".lock"
        for _ in range(500):
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
                break
            except (FileExistsError, PermissionError):
                with contextlib.suppress(OSError):
                    if time.time() - lock.stat().st_mtime > 10:
                        lock.unlink()  # its owner is gone
                time.sleep(0.02)
        else:
            raise Refused("The paper is busy, try again")
        try:
            patiently(self.load)
            yield
            self.save()
        finally:
            with contextlib.suppress(OSError):
                lock.unlink()

    # The tree.

    def at(self, name):
        for i, (other, _) in enumerate(self.order):
            if other == name:
                return i
        raise Refused(f"There is no {name}")

    def end(self, i):
        """Where the branch that starts at i ends."""
        depth = self.order[i][1]
        return next((j for j in range(i + 1, len(self.order)) if self.order[j][1] <= depth), len(self.order))

    def add(self, name, parent=None, after=None):
        if not re.fullmatch(NAME, name):
            raise Refused(f"{name} is no name for a node: small letters, digits and -")
        if name in self.nodes:
            raise Refused(f"There is a {name} already")
        if after:
            i = self.at(after)
            place = self.end(i), self.order[i][1]
        elif parent:
            i = self.at(parent)
            place = self.end(i), self.order[i][1] + 1
        else:
            place = len(self.order), 0
        self.order.insert(place[0], (name, place[1]))
        self.nodes[name] = {"title": name, "kind": "plan", "introduces": "", "long": "", "text": ""}

    def cut(self, name):
        """Takes a branch out. What was in it stays in the state, so that a part that is cut in one place and pasted in another is still the same one."""
        i = self.at(name)
        for other, _ in self.order[i:self.end(i)]:
            self.state["removed"][other] = self.nodes.pop(other)
        del self.order[i:self.end(i)]

    def now(self, name):
        return {key: self.nodes[name][key] for key in ("title", "text")}

    # Talking.

    def thread(self, node, by, kind, text, **more):
        self.at(node)
        number = max((int(thread["id"][1:]) for thread in self.talk), default=0) + 1
        self.talk.append({"id": f"T{number}", "node": node, "by": by, "kind": kind, "text": text, "round": self.state["round"], "open": True, "replies": []} | more)
        return self.talk[-1]

    def find(self, number):
        for thread in self.talk:
            if thread["id"] == number:
                return thread
        raise Refused(f"There is no thread {number}")

    @staticmethod
    def waits_for(thread):
        """Who has to say something next."""
        last = thread["replies"][-1]["by"] if thread["replies"] else thread["by"]
        return None if not thread["open"] else "author" if last == "claude" else "claude"

    # What the author does, from the page.

    def merge(self, parts, base):
        """Takes over the document as the author has it now. `base` is what the page last had from here, so this knows who changed what.
        If both changed a part, the author's words stay and Claude's become a suggestion."""
        text = lambda one: {"title": one["title"], "text": one["text"]}
        was = {one["id"]: one for one in base}
        order, kept = [], set()
        for one in parts:
            name, new = one["id"], text(one)
            if not re.fullmatch(NAME, name) or name in kept:
                raise Refused(f"{name} is no name for a part")
            before = text(was[name]) if name in was else None
            if name in self.nodes:
                now = self.now(name)
                if new != before:
                    if now not in (before, new):
                        self.thread(name, "claude", "suggest", "I changed this while you were writing.", title=now["title"], new=now["text"])
                    self.nodes[name] |= new
            elif before == new:
                continue  # Claude took it out, and the author had nothing to do with it
            else:
                self.nodes[name] = (self.state["removed"].pop(name, None) or {"kind": "plan", "introduces": "", "long": ""}) | new
            kept.add(name)
            order.append((name, one["depth"]))
        for name in was:
            if name not in kept and name in self.nodes:
                self.state["removed"][name] = self.nodes.pop(name)
        if [(one["id"], one["depth"]) for one in parts] != [(one["id"], one["depth"]) for one in base]:
            before = None  # what Claude added meanwhile goes behind what it stood behind
            for name, depth in self.order:
                if name in self.nodes and name not in kept:
                    place = next((i + 1 for i, (other, _) in enumerate(order) if other == before), len(order))
                    order.insert(place, (name, depth))
                before = name if name in self.nodes else before
            self.order = order
        self.order = [(name, depth) for name, depth in self.order if name in self.nodes]
        deepest = -1  # no part can be two levels below the one before it
        for i, (name, depth) in enumerate(self.order):
            deepest = min(max(int(depth), 0), deepest + 1)
            self.order[i] = name, deepest

    def do(self, op):
        what = op.get("do")
        if what == "save":
            self.merge(op["parts"], op["base"])
            for number, place in op.get("places", {}).items():  # the words that a comment is about change with the text
                thread = next((one for one in self.talk if one["id"] == number), None)
                if thread and place["node"] in self.nodes:
                    thread |= {"node": place["node"], "quote": place["quote"]}
        elif what == "comment":
            return self.thread(op["node"], "author", "comment", said(op), quote=op.get("quote", "").strip())["id"]
        elif what == "reply":
            thread = self.find(op["thread"])
            thread["replies"].append({"by": "author", "text": said(op)})
            thread["open"] = True
        elif what in ("rewrite", "erase"):
            thread = self.find(op["thread"])
            number = op.get("reply")
            one = thread if number is None else thread["replies"][number]
            if one["by"] != "author":
                raise Refused("This is not yours")
            if what == "rewrite":
                one["text"] = said(op)
            elif number is None:
                self.talk.remove(thread)
            else:
                del thread["replies"][number]
        elif what in ("resolve", "reopen"):
            self.find(op["thread"])["open"] = what == "reopen"
        elif what == "accept":
            thread = self.find(op["thread"])
            if thread["kind"] != "suggest" or not thread["open"]:
                raise Refused("This is no open suggestion")
            self.nodes[thread["node"]] |= {"title": thread["title"], "text": thread["new"]}
            self.state["mine"][thread["node"]] = self.now(thread["node"])
            thread["open"] = False
        elif what == "send":
            self.state |= {"turn": "claude", "note": "", "seen": {name: self.now(name) for name in self.nodes}}
        else:
            raise Refused(f"What is {what}?")

    # What Claude does.

    def grow(self, batch):
        """Puts nodes in. What the author wrote is never replaced: there the new text becomes a suggestion, unless a comment asked for it (`replace`)."""
        for item in batch:
            name = item["id"]
            if name not in self.nodes:
                self.add(name, parent=item["parent"])
            edited = name in self.state["mine"] and self.state["mine"][name] != self.now(name) or name not in self.state["mine"] and self.nodes[name]["text"]
            fields = item["fields"]
            if item["text"]:
                if edited and not fields.get("replace"):
                    self.thread(name, "claude", "suggest", fields.get("why", ""), title=item["title"] or self.nodes[name]["title"], new=item["text"])
                else:
                    self.nodes[name] |= {"title": item["title"] or self.nodes[name]["title"], "text": item["text"]}
                    self.state["mine"][name] = self.now(name)
                self.nodes[name] |= {key: fields[key] for key in ("kind", "introduces", "long") if key in fields}
            for kind, text, guess in item["asks"]:
                self.thread(name, "claude", kind, text, guess=guess)

    def changed_by_author(self, name):
        return name in self.state["mine"] and self.state["mine"][name] != self.now(name)

    def inbox(self):
        out = [f"Round {self.state['round']}, turn: {self.state['turn']}. {self.state['note']}".strip()]
        for name, _ in self.order:
            node, lines = self.nodes[name], []
            if name not in self.state["mine"]:
                lines.append("  written by the author:\n" + indent(f"{node['title']}\n{node['text']}"))
            elif self.changed_by_author(name):
                was = self.state["mine"][name]
                lines.append("  edited by the author (- Claude's, + the author's):\n" + indent("\n".join(list(difflib.unified_diff(
                    sentences(was), sentences(self.now(name)), lineterm="", n=0))[2:])))
            for thread in self.talk:
                if thread["node"] == name and self.waits_for(thread) == "claude":
                    quote = f' on "{thread["quote"]}"' if thread.get("quote") else ""
                    said = [f"{thread['by']}, {thread['kind']}{quote}: {thread['text']}"] + ([f"claude guessed: {thread['guess']}"] if thread.get("guess") else [])
                    lines.append(f"  {thread['id']} " + "\n     ".join(said + [f"{reply['by']}: {reply['text']}" for reply in thread["replies"]]))
            if lines:
                out.append(f"\n{name} ({node['kind']}) {node['title']}\n" + "\n".join(lines))
        order = ["  " * depth + name for name, depth in self.order]
        if self.state["order"] and order != self.state["order"]:
            out.append("\nThe order changed:\n" + indent("\n".join(list(difflib.unified_diff(self.state["order"], order, lineterm="", n=1))[2:])))
        gone = [name for name in self.state["mine"] if name not in self.nodes]
        if gone:
            out.append(f"\nTaken out by the author (the text is under `removed` in state.json): {', '.join(gone)}")
            out += [f"  {thread['id']} on {thread['node']}: {thread['text']}" for thread in self.talk if thread["node"] in gone and self.waits_for(thread) == "claude"]
        return "\n".join(out)

    def finish(self, note):
        self.state |= {"round": self.state["round"] + 1, "turn": "author", "note": note, "order": ["  " * depth + name for name, depth in self.order]}

    # What can be checked without reading.

    def problems(self):
        found, first = {name: [] for name in self.nodes}, {}
        for place, (name, _) in enumerate(self.order):
            for term in filter(None, (term.strip() for term in self.nodes[name]["introduces"].split(","))):
                first.setdefault(term, place)
        for place, (name, depth) in enumerate(self.order):
            node, say = self.nodes[name], found[name].append
            figures = [line for line in node["text"].splitlines() if line.startswith("::")]
            prose = "\n".join(line for line in re.sub(r"```.*?```", "", node["text"], flags=re.S).splitlines() if not line.startswith("::"))
            words = len(re.findall(r"\w[\w'’.-]*", prose))
            if words > LIMITS[node["kind"]] and not node["long"]:
                say(f"{words} words, the limit is {LIMITS[node['kind']]}")
            if node["kind"] == "plan":
                lines = [line for line in prose.splitlines() if line.strip()]
                if sum(line.lstrip().startswith(("- ", "* ")) for line in lines) * 2 > len(lines):
                    say("a plan is no list of parts")
            for figure in figures:
                kind, _, rest = figure[2:].partition(" ")
                if kind not in FIGURES:
                    say(f"no such figure: {kind}")
                elif kind in ("flyer", "steps") and not (ROOT / re.split("[|;]", rest)[0].strip()).is_file():
                    say(f"no such flyer: {re.split('[|;]', rest)[0].strip()}")
            if node["kind"] == "leaf":
                if len(figures) > 1:
                    say("more than one figure")
                if any(figure.startswith("::plan") for figure in figures):
                    say("its figure is not made yet")
                for term, introduced in first.items():
                    if introduced > place and re.search(rf"\b{re.escape(term)}s?\b", prose, re.I):
                        say(f"“{term}” is only explained later, in {self.order[introduced][0]}")
                for phrase in WORN:
                    if re.search(rf"\b{re.escape(phrase)}\b", prose, re.I):
                        say(f"worn phrase: {phrase}")
        return found

    def for_page(self):
        return {"round": self.state["round"], "turn": self.state["turn"], "note": self.state["note"], "version": self.version(),
                "parts": [{"id": name, "depth": depth, **self.nodes[name], "seen": self.state["seen"].get(name)} for name, depth in self.order],
                "talk": [thread | {"waits": self.waits_for(thread)} for thread in self.talk if thread["node"] in self.nodes]}

    def version(self):
        """Changes whenever a file does, also when an editor changed it."""
        files = [self.folder / name for name in ("outline.txt", "talk.json", "state.json")] + sorted((self.folder / "text").glob("*.md"))
        return hashlib.sha256("".join(f"{path.name}{path.stat().st_mtime_ns}" for path in files if path.exists()).encode()).hexdigest()[:16]


def said(op):
    text = op["text"].strip()
    if not text:
        raise Refused("There is nothing in it")
    return text


def indent(text):
    return "\n".join("    " + line for line in text.splitlines())


def sentences(node):
    return [node["title"]] + [part for part in re.split(r"(?<=[.!?:])\s+|\n+", node["text"]) if part]


def read_batch(text):
    """Nodes to put in. Each begins with `=== id < parent | Title`, then lines `field: value` (kind, introduces, long, why, replace), an empty line and the text.
    Lines that begin with ?? ask something, with !! disagree, with ~~ mark what the author has to check; ` || ` begins a guess."""
    batch = []
    for part in re.split(r"(?m)^=== ", text)[1:]:
        head, _, rest = part.partition("\n")
        match = re.fullmatch(r"([a-z0-9-]+)(?: < ([a-z0-9-]+))?(?: \| (.+))?", head.strip())
        if not match:
            raise Refused(f"No head of a node: {head}")
        fields, lines, asks = {}, [], []
        rest = rest.splitlines()
        while rest and (field := re.fullmatch(r"(kind|introduces|long|why|replace): (.+)", rest[0])):
            fields[field[1]] = field[2]
            rest.pop(0)
        for line in rest:
            kind = next((kind for kind, sign in ASKS.items() if line.startswith(sign + " ")), None)
            if kind:
                said, _, guess = line[3:].partition(" || ")
                asks.append((kind, said.strip(), guess.strip()))
            else:
                lines.append(line)
        if fields.get("kind", "plan") not in LIMITS:
            raise Refused(f"{match[1]}: a node is a plan or a leaf")
        batch.append({"id": match[1], "parent": match[2], "title": match[3], "fields": fields, "text": "\n".join(lines).strip(), "asks": asks})
    return batch


BUNDLE = ROOT / "viewer/paper/vendor.js"


def bundle():
    """The editor that the page uses comes in many small packages: they become one file, again when they change."""
    source, lock = ROOT / "viewer/paper/vendor.src.js", ROOT / "viewer/package-lock.json"
    if not BUNDLE.exists() or BUNDLE.stat().st_mtime < max(source.stat().st_mtime, lock.stat().st_mtime):
        if not (ROOT / "viewer/node_modules/esbuild").exists():
            raise SystemExit("First: npm ci --prefix viewer")
        subprocess.run("npm run --silent paper", cwd=ROOT / "viewer", shell=True, check=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves the page from its sources, so that a reload shows every change, and the paper itself."""
    paper = None
    extensions_map = http.server.SimpleHTTPRequestHandler.extensions_map | {".js": "text/javascript", ".wasm": "application/wasm", ".flyer": "application/octet-stream"}

    def translate_path(self, path):
        path = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        for start, folder in (("/vendor/", ROOT / "viewer/node_modules/three/build"), ("/flyers/", ROOT / "flyers"), ("/paper/scenes/", ROOT / "paper/scenes"), ("/", ROOT / "viewer")):
            if path == "/fastflyer.wasm":
                return str(ROOT / "target/wasm32-unknown-unknown/release/fastflyer.wasm")
            if path.startswith(start):
                file = (folder / path[len(start):]).resolve()
                return str(file if file.is_relative_to(folder) else folder / "missing")
        return str(ROOT / "missing")

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def ours(self):
        """Other web sites that are open in the browser cannot read or change the paper."""
        here = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in here and (origin is None or origin.removeprefix("http://") in here)

    def answer(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if not self.ours():
            return self.answer(403, {"error": "Not from here"})
        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/paper/")
            return self.end_headers()
        if path == "/api/version":
            return self.answer(200, {"version": patiently(self.paper().version)})
        if path == "/api/paper":
            return self.answer(200, patiently(lambda: self.paper().for_page()))
        super().do_GET()

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not self.ours() or self.headers.get("Content-Type") != "application/json" or size > 1_000_000:
            return self.answer(403, {"error": "Not from here"})
        try:
            op, paper = json.loads(self.rfile.read(size)), self.paper()
            with paper.changing():
                made = paper.do(op)
            self.answer(200, paper.for_page() | {"made": made})
        except Refused as error:
            self.answer(409, {"error": str(error)} | self.paper().for_page())
        except (KeyError, TypeError, ValueError) as error:
            self.answer(400, {"error": f"Not understood: {error!r}"})

    def log_message(self, *_):
        pass


def serve(folder=ROOT / "paper", port=PORT):
    class Here(Handler):
        paper = staticmethod(lambda: Paper(folder))
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), Here)


def main(args):
    paper, (what, *rest) = Paper(), args or ["serve"]
    if what == "serve":
        bundle()
        server = serve()
        print(f"http://127.0.0.1:{PORT}/paper/", flush=True)
        if "--quiet" not in rest:
            webbrowser.open(f"http://127.0.0.1:{PORT}/paper/")
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
    elif what == "inbox":
        print(paper.inbox())
    elif what == "check":
        for name, said in paper.problems().items():
            for one in said:
                print(f"{name}: {one}")
    elif what == "wait":
        while Paper().state["turn"] != "claude":
            time.sleep(2)
        print(Paper().inbox())
    elif what in ("grow", "reply", "close", "cut", "finish"):
        with paper.changing():
            if what == "grow":
                paper.grow(read_batch(Path(rest[0]).read_text(encoding="utf-8")))
            elif what == "reply":
                paper.find(rest[0])["replies"].append({"by": "claude", "text": " ".join(rest[1:])})
            elif what == "finish":
                paper.finish(" ".join(rest))
            else:
                for name in rest:
                    if what == "cut":
                        paper.cut(name)
                        paper.state["mine"].pop(name, None)
                    else:
                        paper.find(name)["open"] = False
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main(sys.argv[1:])
    except Refused as error:
        raise SystemExit(str(error))
