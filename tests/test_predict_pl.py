"""tools/predict_pl.py: reads rhythms right, and the records of the bank are where it says."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import predict_pl  # noqa: E402


class PredictTest(unittest.TestCase):
    def test_runs_and_rests_do_not_depend_on_where_the_word_begins(self):
        word = '1010101000001010100000'
        for turn in range(len(word)):
            runs, rests = predict_pl.look(word[turn:] + word[:turn])
            self.assertEqual((sorted(runs), rests), ([3, 4], [4, 4]))
        self.assertEqual(predict_pl.look('m.m...m.m...'), ([2, 2], [2, 2]))

    def test_letters_and_words_are_the_same_rhythm(self):
        for name in ('mmwmmw', 'mmmmwwv', 'mvmvmvmv', 'mmmmwwmmmww'):
            self.assertEqual(predict_pl.letters(predict_pl.word_of(name)), name)
        self.assertEqual(predict_pl.word_of('m.m...m.m...'), predict_pl.word_of('mmwmmw'))

    def test_the_best_rhythm_has_all_moves_and_rests_long_enough(self):
        for cycle in range(6, 30):
            for moves in range(1, cycle // 2):
                word = predict_pl.best(moves, cycle)
                self.assertEqual(word is None, cycle - 2 * moves < 4)
                if word:
                    self.assertEqual((len(word), word.count('1')), (cycle, moves))
                    self.assertGreaterEqual(min(predict_pl.look(word)[1]), 4)

    def test_the_records_of_the_bank_are_near(self):
        records = {(2, 8): 6, (3, 10): 10, (4, 13): 14, (4, 12): 14, (5, 14): 19, (6, 16): 22, (7, 18): 26}
        for (moves, cycle), pl in records.items():
            self.assertTrue(list((ROOT / 'flyers' / 'bank' / f'pl{pl}').glob('*.flyer')))
            self.assertLessEqual(abs(predict_pl.whole(predict_pl.said(predict_pl.best(moves, cycle))) - pl), 2)
        self.assertIsNone(predict_pl.said('m.m...m.m...'))


if __name__ == '__main__':
    unittest.main()
