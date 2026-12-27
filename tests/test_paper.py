import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from paper.paper import Paper, Refused, read_batch, serve

BATCH = """=== one | First
A plan for the first chapter.
?? How? || Like this

=== two < one | Second
kind: leaf
introduces: slot
A slot is two ticks.
"""


class PaperTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.act(lambda paper: (paper.grow(read_batch(BATCH)), paper.finish("")))

    def act(self, what):
        paper = Paper(self.folder)
        with paper.changing():
            made = what(paper)
        return made

    def do(self, **op):
        return self.act(lambda paper: paper.do(op))

    def now(self):
        return Paper(self.folder)

    def test_a_batch_comes_back_from_disk(self):
        paper = self.now()
        self.assertEqual(paper.order, [("one", 0), ("two", 1)])
        self.assertEqual(paper.nodes["two"]["kind"], "leaf")
        self.assertEqual(paper.nodes["two"]["text"], "A slot is two ticks.")
        self.assertEqual((paper.talk[0]["text"], paper.talk[0]["guess"]), ("How?", "Like this"))
        self.assertEqual(paper.waits_for(paper.talk[0]), "author")

    def parts(self):
        paper = self.now()
        return [{"id": name, "depth": depth, **paper.now(name)} for name, depth in paper.order]

    def write(self, change, base=None):
        """The author changes the document on the page."""
        base = base or self.parts()
        parts = [dict(part) for part in base]
        change(parts)
        self.do(do="save", parts=parts, base=base)

    def test_words_of_the_author_are_only_replaced_when_accepted(self):
        self.write(lambda parts: parts[1].update(text="Mine."))
        self.act(lambda paper: paper.grow(read_batch("=== two | Better\nClaude's.")))
        paper = self.now()
        self.assertEqual(paper.nodes["two"]["text"], "Mine.")
        self.assertEqual(paper.talk[-1]["kind"], "suggest")
        self.do(do="accept", thread=paper.talk[-1]["id"])
        self.assertEqual(self.now().now("two"), {"title": "Better", "text": "Claude's."})
        self.assertFalse(self.now().changed_by_author("two"))

    def test_both_write_at_once(self):
        base = self.parts()
        self.act(lambda paper: paper.grow(read_batch("=== one | First\nAnother plan.\n\n=== two | Second\nClaude's.\n\n=== three < one | Third\nNew.")))
        self.write(lambda parts: parts[1].update(text="Mine."), base)
        paper = self.now()
        self.assertEqual([paper.nodes[name]["text"] for name in ("one", "two", "three")], ["Another plan.", "Mine.", "New."])
        self.assertEqual([(thread["kind"], thread["new"]) for thread in paper.talk[1:]], [("suggest", "Claude's.")])

    def test_moving_while_claude_adds_a_part(self):
        self.act(lambda paper: paper.grow(read_batch("=== last | Last\nEnd.")))
        base = self.parts()
        self.act(lambda paper: paper.grow(read_batch("=== three < one | Third\nNew.")))
        self.write(lambda parts: parts.insert(0, parts.pop()), base)
        self.assertEqual(self.now().order, [("last", 0), ("one", 0), ("two", 1), ("three", 1)])

    def test_a_part_that_is_cut_and_pasted_is_the_same(self):
        gone = []
        self.write(lambda parts: gone.append(parts.pop()))
        self.assertNotIn("two", self.now().nodes)
        self.assertIn("Taken out by the author", self.now().inbox())
        self.write(lambda parts: parts.extend(gone))
        self.assertEqual((self.now().nodes["two"]["kind"], self.now().nodes["two"]["introduces"]), ("leaf", "slot"))
        self.assertFalse(self.now().changed_by_author("two"))

    def test_levels_never_jump(self):
        self.write(lambda parts: (parts[0].update(depth=2), parts.append({"id": "own-1", "depth": 2, "title": "", "text": ""})))
        self.assertEqual(self.now().order, [("one", 0), ("two", 1), ("own-1", 2)])
        self.assertEqual(self.now().nodes["own-1"]["title"], "")

    def test_inbox_says_what_the_author_did(self):
        self.do(do="comment", node="one", text="Too long", quote="A plan")
        self.do(do="reply", thread="T1", text="No, like that")
        self.write(lambda parts: parts[1].update(text="A slot is 2 ticks."))
        inbox = self.now().inbox()
        for said in ("Too long", "No, like that", "-A slot is two ticks.", "+A slot is 2 ticks."):
            self.assertIn(said, inbox)
        self.assertEqual(self.now().waits_for(self.now().talk[0]), "claude")

    def test_the_author_can_change_and_delete_only_their_own_words(self):
        self.do(do="reply", thread="T1", text="Yess")
        self.do(do="rewrite", thread="T1", reply=0, text="Yes")
        self.assertEqual(self.now().talk[0]["replies"], [{"by": "author", "text": "Yes"}])
        self.do(do="erase", thread="T1", reply=0)
        for what in ("rewrite", "erase"):
            with self.assertRaises(Refused):
                self.do(do=what, thread="T1", text="x")
        made = self.do(do="comment", node="one", text="Mine")
        self.do(do="erase", thread=made)
        self.assertEqual([thread["id"] for thread in self.now().talk], ["T1"])

    def test_reading_while_someone_saves(self):
        stop, wrong, count = threading.Event(), [], []

        def read():
            while not stop.is_set():
                try:
                    count.append(len(self.now().for_page()["parts"]))
                except Exception as error:
                    wrong.append(repr(error))
        reader = threading.Thread(target=read)
        reader.start()
        for number in range(40):
            self.write(lambda parts: parts[1].update(text=f"{number}"))
        stop.set()
        reader.join()
        self.assertEqual(wrong, [])
        self.assertGreater(len(count), 5)

    def test_checks(self):
        self.act(lambda paper: paper.grow(read_batch("=== early | Early\nkind: leaf\nTwo slots.\n::flyer flyers/none.flyer\n\n=== long < early | Long\n" + "word " * 61)))
        self.write(lambda parts: parts.insert(0, parts.pop(next(i for i, part in enumerate(parts) if part["id"] == "early"))))
        problems = self.now().problems()
        self.assertTrue(any("only explained later" in one for one in problems["early"]))
        self.assertTrue(any("no such flyer" in one for one in problems["early"]))
        self.assertTrue(any("the limit is 60" in one for one in problems["long"]))

    def test_names_cannot_leave_the_folder(self):
        for name in ("../x", "a/b", "A", ""):
            with self.assertRaises(Refused):
                self.act(lambda paper: paper.add(name))

    def test_the_server_only_listens_to_its_own_page(self):
        server = serve(self.folder, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        port = server.server_port

        def ask(method, path, body=None, **headers):
            connection = http.client.HTTPConnection("127.0.0.1", port)
            connection.request(method, path, body, headers)
            answer = connection.getresponse()
            said = answer.read()
            connection.close()
            return answer.status, said
        op = json.dumps({"do": "send"})
        kind = {"Content-Type": "application/json"}
        self.assertEqual(ask("POST", "/api/do", op, Origin="http://elsewhere.example", **kind)[0], 403)
        self.assertEqual(ask("POST", "/api/do", op, **{"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(ask("GET", "/api/paper", Host="elsewhere.example")[0], 403)
        self.assertEqual(self.now().state["turn"], "author")
        self.assertEqual(ask("POST", "/api/do", op, Origin=f"http://127.0.0.1:{port}", **kind)[0], 200)
        self.assertEqual(self.now().state["turn"], "claude")
        for path in ("/../CLAUDE.md", "/%2e%2e/CLAUDE.md", "/flyers/../CLAUDE.md", "/..%5cCLAUDE.md"):
            self.assertEqual(ask("GET", path)[0], 404, path)


if __name__ == "__main__":
    unittest.main()
