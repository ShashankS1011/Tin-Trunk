from tintrunk.folding import LANGUAGES, fold, fold_word, words


def test_words_keep_vowel_signs() -> None:
    assert words("कल मिलते हैं। OK, ಬೇಕು!") == ["कल", "मिलते", "हैं", "ok", "ಬೇಕು"]


def test_numbers_and_unknown_scripts_stay() -> None:
    assert fold("1000 புத்தகம் abc1") == "1000 புத்தகம் abc1"


def test_every_letter_of_a_table_gives_a_key() -> None:
    for lang in LANGUAGES:
        for char in [*lang.consonants, *lang.vowels]:
            assert all(k.isascii() and k for k in fold_word(char)), (lang.name, char)


def test_fold_word_result_is_cached_and_immutable() -> None:
    first = fold_word("kal")
    assert isinstance(first, frozenset)
    assert fold_word("kal") is first
    assert fold_word.cache_info().maxsize is not None
