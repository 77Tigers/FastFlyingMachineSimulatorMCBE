import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
from picture import graph_text


class GraphText(unittest.TestCase):
    """Every format in which we write graphs becomes the one that the page reads."""

    def read(self, said, line=''):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / 'graph'
            path.write_text(said, encoding='utf8')
            return json.loads(graph_text(f'{path}{line}'))

    def test_a_timing_file_with_a_dot(self):
        got = self.read('word 101000\nword 001010\nword 100010\ndot 1 2\narrow 0 push 3 2\narrow 1 pull 0 1\n')
        self.assertEqual(got, {'arrows': ['1-dot1', '2-dot1', 'dot1>0 2', '0<1 1'], 'cycle': 6})

    def test_what_the_page_copies(self):
        said = {'segments': {'A': [0, 0], 'B': [9, 0]}, 'arrows': ['A>B 3', 'B<A 1'], 'cycle': 12}
        self.assertEqual(self.read(json.dumps(said)), said)

    def test_a_line_of_a_log(self):
        rows = [{'text': 'word 10\nword 01\narrow 0 push 1 1\n'}, {'words': ['1000', '0010'], 'arrows': [[0, 'pull', 1, 1]], 'loads': [3, 3]}]
        said = '\n'.join(map(json.dumps, rows))
        self.assertEqual(self.read(said, ':1'), {'arrows': ['1>0 1'], 'cycle': 2})
        self.assertEqual(self.read(said, ':2'), {'arrows': ['1<0 1'], 'cycle': 4})


if __name__ == '__main__':
    unittest.main()
