import pytest

from vaani.lenses import get_lens


def test_builtin_lookup_is_case_insensitive():
    assert get_lens("Email").name == "email"


def test_translate_builds_lens_on_the_fly():
    lens = get_lens("translate:Hindi")
    assert "hindi" in lens.instruction


def test_translate_without_language_rejected():
    with pytest.raises(ValueError):
        get_lens("translate:")


def test_unknown_lens_lists_valid_names():
    with pytest.raises(ValueError, match="Valid: plain"):
        get_lens("nope")
