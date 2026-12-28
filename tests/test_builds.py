import sys
import unittest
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


if __name__ == '__main__':
    unittest.main()
