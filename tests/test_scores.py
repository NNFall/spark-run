import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scores import ScoreBoard


class ScoreBoardTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "data" / "scores.db"
        self.board = ScoreBoard(self.path)

    def test_empty_and_reopened_database(self):
        self.assertEqual(self.board.top(), [])
        self.board.save("  Пилот  ", 0)
        self.assertEqual(ScoreBoard(self.path).top(), [("Пилот", 0)])

    def test_only_personal_best_is_kept(self):
        self.board.save("Искра", 40)
        self.board.save(" искра ", 20)
        self.board.save("ИСКРА", 40)
        self.assertEqual(self.board.top(), [("Искра", 40)])
        self.board.save(" исКра ", 60)
        self.assertEqual(self.board.top(), [("исКра", 60)])

    def test_top_five_with_ties(self):
        results = [
            ("Z", 5), ("Max", 40), ("Fox", 80), ("alex", 40),
            ("Kit", 10), ("Bo", 5), ("MAX", 20),
        ]
        for name, score in results:
            self.board.save(name, score)
        self.assertEqual(self.board.top(), [
            ("Fox", 80), ("alex", 40), ("Max", 40), ("Kit", 10), ("Bo", 5)
        ])

    def test_quotes_in_name(self):
        self.board.save("O'Neil", 8)
        self.assertEqual(self.board.top(), [("O'Neil", 8)])

    def test_invalid_result(self):
        for name, score in [("", 7), ("   ", 1), ("Лис", -1), ("Лис", 2.5)]:
            with self.subTest(name=name, score=score):
                with self.assertRaises(ValueError):
                    self.board.save(name, score)
        self.assertEqual(self.board.top(), [])


if __name__ == "__main__":
    unittest.main()
