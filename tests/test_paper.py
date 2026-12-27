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

    def test_words_of_the_author_are_only_replaced_when_accepted(self):
        self.do(do="edit", node="two", title="Second", text="Mine.", base=self.now().now("two"))
        new = "=== two | Better\nClaude's."
        self.act(lambda paper: paper.grow(read_batch(new)))
        paper = self.now()
        self.assertEqual(paper.nodes["two"]["text"], "Mine.")
        self.assertEqual(paper.talk[-1]["kind"], "suggest")
        self.do(do="accept", thread=paper.talk[-1]["id"])
        self.assertEqual(self.now().now("two"), {"title": "Better", "text": "Claude's."})
        self.assertFalse(self.now().changed_by_author("two"))

    def test_an_edit_of_an_old_version_is_refused(self):
        base = self.now().now("one")
        self.act(lambda paper: paper.grow(read_batch("=== one | First\nAnother plan.")))
        with self.assertRaises(Refused):
            self.do(do="edit", node="one", title="x", text="y", base=base)
        self.assertEqual(self.now().nodes["one"]["text"], "Another plan.")

    def test_inbox_says_what_the_author_did(self):
        self.do(do="verdict", node="one", verdict="rework")
        self.do(do="comment", node="one", text="Too long", quote="A plan")
        self.do(do="reply", thread="T1", text="No, like that")
        self.do(do="edit", node="two", title="Second", text="A slot is 2 ticks.", base=self.now().now("two"))
        inbox = self.now().inbox()
        for said in ("verdict: rework", "Too long", "No, like that", "-A slot is two ticks.", "+A slot is 2 ticks."):
            self.assertIn(said, inbox)
        self.assertEqual(self.now().waits_for(self.now().talk[0]), "claude")

    def test_adding_moving_and_cutting_keep_branches_together(self):
        new = self.do(do="add", node="one")
        self.assertEqual(self.now().order, [("one", 0), ("two", 1), (new, 0)])
        self.do(do="move", node=new, way=-1)
        self.assertEqual(self.now().order, [(new, 0), ("one", 0), ("two", 1)])
        self.do(do="move", node="two", way=-1)
        self.assertEqual(self.now().order, [(new, 0), ("one", 0), ("two", 1)], "an only child stays")
        self.act(lambda paper: paper.cut("one"))
        self.assertEqual(self.now().order, [(new, 0)])
        self.assertEqual([path.stem for path in (self.folder / "text").glob("*.md")], [new])

    def test_checks(self):
        self.act(lambda paper: paper.grow(read_batch("=== early | Early\nkind: leaf\nTwo slots.\n::flyer flyers/none.flyer\n\n=== long < early | Long\n" + "word " * 61)))
        self.act(lambda paper: paper.do({"do": "move", "node": "early", "way": -1}))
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
        op = json.dumps({"do": "verdict", "node": "one", "verdict": "go"})
        kind = {"Content-Type": "application/json"}
        self.assertEqual(ask("POST", "/api/do", op, Origin="http://elsewhere.example", **kind)[0], 403)
        self.assertEqual(ask("POST", "/api/do", op, **{"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(ask("GET", "/api/paper", Host="elsewhere.example")[0], 403)
        self.assertEqual(self.now().state["verdict"], {})
        self.assertEqual(ask("POST", "/api/do", op, Origin=f"http://127.0.0.1:{port}", **kind)[0], 200)
        self.assertEqual(self.now().state["verdict"], {"one": "go"})
        for path in ("/../CLAUDE.md", "/%2e%2e/CLAUDE.md", "/flyers/../CLAUDE.md", "/..%5cCLAUDE.md"):
            self.assertEqual(ask("GET", path)[0], 404, path)


if __name__ == "__main__":
    unittest.main()
