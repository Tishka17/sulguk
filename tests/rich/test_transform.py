import pytest

pytest.importorskip("aiogram")

import aiogram.types
from aiogram.types import InputRichMessage

from sulguk import transform_rich

HTML = '<h2>T</h2><p><a href="/a">l</a></p>'
BASE = "https://e.com/"


def test_html_is_default():
    expected = InputRichMessage(
        html='<h2>T</h2><p><a href="https://e.com/a">l</a></p>',
    )

    assert transform_rich(HTML, base_url=BASE) == expected
    assert transform_rich(HTML, mode="html", base_url=BASE) == expected


def test_blocks():
    result = transform_rich("<h2>T</h2><p>a</p>", mode="blocks")

    assert result == InputRichMessage(
        blocks=[
            {"type": "heading", "text": "T", "size": 2},
            {"type": "paragraph", "text": "a"},
        ],
    )


@pytest.mark.parametrize("raw_html", [None, "", "  "])
def test_empty(raw_html):
    assert transform_rich(raw_html) == InputRichMessage(html="")
    assert transform_rich(raw_html, mode="blocks") == InputRichMessage(
        blocks=[],
    )


@pytest.mark.parametrize("mode", ["xml", None])
def test_unknown_mode(mode):
    with pytest.raises(ValueError, match="Unknown rich mode"):
        transform_rich("a", mode=mode)


def test_old_aiogram(monkeypatch):
    monkeypatch.delattr(aiogram.types, "InputRichMessage")

    with pytest.raises(ImportError, match="aiogram>=3.31"):
        transform_rich("a")
