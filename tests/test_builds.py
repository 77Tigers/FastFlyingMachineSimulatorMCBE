import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / 'flyers' / 'data'))
import builds

TEXT = 'word 1100\nword 0011\narrow 0 pull 1 2\narrow 1 push 0 2\n'
GRAPH = ['1100', '0011'], {(0, 'pull', 1): 2, (1, 'push', 0): 2}, 2, 4


class GraphOf(unittest.TestCase):
    def test_the_graph_may_only_be_a_name(self):
        self.assertEqual(builds.graph_of({'graph': '3f2a9c', 'text': TEXT}), GRAPH)

    def test_the_graph_may_be_the_text_itself(self):
        self.assertEqual(builds.graph_of({'graph': TEXT}), GRAPH)

    def test_only_a_name_is_no_graph(self):
        self.assertIsNone(builds.graph_of({'graph': '3f2a9c'}))


class Read(unittest.TestCase):
    def test_builds_go_in_and_what_the_estimate_said_does_not(self):
        rows = {'build': {'steps': 1333}, 'build of a search': {'steps': 1333, 'expected': 15.5}, 'estimate': {'expected': 15.5, 'pl': 16}}
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / 'log.jsonl'
            log.write_text('\n'.join(json.dumps({'text': TEXT, 'loads': [5, 6], 'how': how, **row}) for how, row in rows.items()))
            known = builds.Builds(':memory:')
            self.assertEqual(known.read(str(log)), (2, 1))
            self.assertEqual([how for _, _, how in known.rows()], ['build', 'build of a search'])

    def test_a_log_may_be_on_another_drive(self):
        with unittest.mock.patch.object(builds.os.path, 'relpath', side_effect=ValueError('path is on mount C:, start on mount D:')):
            self.test_builds_go_in_and_what_the_estimate_said_does_not()


if __name__ == '__main__':
    unittest.main()
