"""Regression tests for ambiguous palindrome phrases."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from lancini import main


class PhraseTests(TestCase):
    """Exercise the CSV writer without running a full corpus search."""

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "palindromes.csv"
        self.enterContext(
            patch.multiple(
                main,
                PALINDROMES_PATH=self.path,
                VALID_CHARACTERS="al",
                MAX_PALINDROME_LENGTH=3,
                PALINDROME_BUFFER=1,
            )
        )

    def test_all_splits_without_duplicates(self):
        corpus = {"a", "al", "la", "ala"}
        main.generate_palindromes(corpus)
        main.generate_palindromes(corpus)
        self.assertCountEqual(
            self.path.read_text(encoding="utf-8").splitlines(),
            ["ala,ala", "ala,al a", "ala,a la"],
        )

    def test_multiple_splits_of_the_same_suffix(self):
        phrases = main.generate_phrases("alaala", {"ala", "a", "la"})
        self.assertCountEqual(phrases, ["ala ala", "ala a la", "a la ala", "a la a la"])

    def test_backfill_shorter_palindromes(self):
        self.path.write_text("ala,ala\nalla,al la\n", encoding="utf-8")
        with patch.object(main, "MAX_PALINDROME_LENGTH", 4):
            main.generate_palindromes({"a", "al", "la", "ala"})
        self.assertCountEqual(
            self.path.read_text(encoding="utf-8").splitlines(),
            ["ala,ala", "ala,al a", "ala,a la", "alla,al la", "laal,la al"],
        )
