from unittest.mock import Mock

import pytest

from metagpt.utils import text


@pytest.mark.parametrize("budget", [0, 1])
def test_prompt_chunk_rejects_unsplittable_character(monkeypatch, budget):
    monkeypatch.setitem(text.TOKEN_MAX, "test", 100 + budget)
    # Limit calls so a regression fails instead of repeatedly splitting the same character.
    monkeypatch.setattr(text, "count_output_tokens", Mock(side_effect=[0, 2]))
    with pytest.raises(ValueError, match="token budget"):
        list(text.generate_prompt_chunk("🙂", "{}", "test", ""))


def test_prompt_chunk_splits_at_character_boundary(monkeypatch):
    monkeypatch.setitem(text.TOKEN_MAX, "test", 103)
    monkeypatch.setattr(text, "count_output_tokens", lambda value, model: len(value))
    assert list(text.generate_prompt_chunk("ab", "{}", "test", "")) == ["a", "b"]
