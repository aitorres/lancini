"""
Main module of `lancini` with scripts to generate and store
palindromes in the Spanish language.
"""

import csv
import logging
import sys
from os import makedirs
from pathlib import Path
from typing import Final, Generator

from lancini.cli import Command, get_parser
from lancini.corpus import load_corpus
from lancini.zaloma import generate_zaloma

PALINDROMES_PATH: Final[Path] = Path("data/palindromes.csv")
MAX_PALINDROME_LENGTH: Final[int] = 10
PALINDROME_BUFFER: Final[int] = 20
VALID_CHARACTERS: Final[str] = "abcdefghijklmnñopqrstuvwxyzáéíóúü"

logger = logging.getLogger()


def is_palindrome(phrase: str) -> bool:
    """
    Checks if a phrase is a palindrome.
    """

    return phrase == phrase[::-1]


def load_existing_palindromes() -> set[tuple[str, str]]:
    """
    Loads existing palindromes from the file system.
    """

    makedirs(PALINDROMES_PATH.parent, exist_ok=True)

    if PALINDROMES_PATH.exists() and PALINDROMES_PATH.is_file():
        with open(PALINDROMES_PATH, "r", encoding="utf-8") as palindromes_file:
            rows = csv.reader(palindromes_file)
            return {(row[0], row[1]) for row in rows if len(row) == 2 and all(row)}
    else:
        return set()


def store_palindromes(palindromes: list[tuple[str, str]]) -> None:
    """
    Stores new palindromes to the file system.
    """

    with open(PALINDROMES_PATH, "a+", encoding="utf-8") as palindromes_file:
        palindromes_file.writelines(
            [f"{palindrome[0]},{palindrome[1]}\n" for palindrome in palindromes]
        )


def generate_word(length: int) -> Generator[str, None, None]:
    """
    Generates all words of a given length.
    """

    if length == 1:
        yield from VALID_CHARACTERS
    else:
        for word in generate_word(length - 1):
            for character in VALID_CHARACTERS:
                yield word + character


def generate_phrases(word: str, corpus: set[str]) -> Generator[str, None, None]:
    """Yield every split into corpus words, trying longer prefixes first."""

    for length in range(len(word), 0, -1):
        prefix = word[:length]
        if prefix not in corpus:
            continue
        if length == len(word):
            yield prefix
        else:
            for suffix in generate_phrases(word[length:], corpus):
                yield f"{prefix} {suffix}"


def palindrome_candidates(existing: set[str]) -> Generator[str, None, None]:
    """Backfill older rows before resuming the search at the longest saved length."""

    start = max(map(len, existing), default=3)
    for word in sorted(existing):
        if len(word) < start:
            yield word

    for length in range(start, MAX_PALINDROME_LENGTH + 1):
        logger.info("Generating palindromes of length %d...", length)
        for word in generate_word(length):
            if is_palindrome(word):
                yield word


def generate_palindromes(corpus: set[str]) -> None:
    """
    Performs an exhaustive search to generate palindromes
    by brute force, and stores them to the file system.
    """

    if not corpus:
        logging.error("Corpus is empty!")
        sys.exit(1)

    logging.info("Loading existing palindromes...")
    existing = load_existing_palindromes()
    new_palindromes: list[tuple[str, str]] = []

    logging.info("Generating new palindromes...")
    try:
        for word in palindrome_candidates({word for word, _ in existing}):
            for phrase in generate_phrases(word, corpus):
                if len(phrase.split()) == len(word) or (word, phrase) in existing:
                    continue

                new_palindromes.append((word, phrase))
                if len(new_palindromes) >= PALINDROME_BUFFER:
                    logger.info("Storing palindromes generated to this point...")
                    store_palindromes(new_palindromes)
                    new_palindromes = []
    finally:
        logger.info("Storing remaining palindromes before exiting...")
        store_palindromes(new_palindromes)


def main() -> None:
    """
    Main function of the package.
    """

    parser = get_parser()
    args = parser.parse_args()
    command: Command = args.command

    match command:
        case Command.GENERATE:
            corpus: set[str] = load_corpus()
            generate_palindromes(corpus)
        case Command.ZALOMA:
            generate_zaloma()
        case _:
            logger.error("Command not supported!")
            sys.exit(1)


if __name__ == "__main__":
    main()
