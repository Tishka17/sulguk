import asyncio
import logging
from types import SimpleNamespace

import pytest

pytest.importorskip("aiogram")

import aiogram.methods
from aiogram.methods import (
    AnswerInlineQuery,
    EditEphemeralMessageText,
    EditMessageText,
    SendMessage,
    SendRichMessage,
)
from aiogram.types import (
    InlineQueryResultArticle,
    InputRichMessage,
    InputRichMessageContent,
)

from sulguk import (
    SULGUK_PARSE_MODE,
    AiogramSulgukMiddleware,
    transform_rich,
)

BASE = "https://e.com/"
MARKDOWN = InputRichMessage(markdown="# <div>x")
BLOCKS = InputRichMessage(blocks=[{"type": "divider"}])


def process(method, **kwargs):
    async def make_request(bot, method):
        return method

    middleware = AiogramSulgukMiddleware(base_url=BASE, **kwargs)
    # the middleware reads only bot.default.parse_mode
    bot = SimpleNamespace(default=SimpleNamespace(parse_mode=None))
    asyncio.run(middleware(make_request, bot, method))
    return method


def send(rich_message):
    return SendRichMessage(chat_id=1, rich_message=rich_message)


def edit(rich_message):
    return EditMessageText(chat_id=1, message_id=2, rich_message=rich_message)


def inline(rich_message):
    content = InputRichMessageContent(rich_message=rich_message)
    article = InlineQueryResultArticle(
        id="1",
        title="t",
        input_message_content=content,
    )
    return AnswerInlineQuery(inline_query_id="1", results=[article])


def rich_message_of(method):
    if isinstance(method, AnswerInlineQuery):
        return method.results[0].input_message_content.rich_message
    return method.rich_message


@pytest.mark.parametrize(
    ("rich", "source", "expected"),
    [
        pytest.param(
            "html",
            InputRichMessage(
                html='<div class="x"><a href="/a">l</a>\n\n  <b>b</b></div>',
            ),
            InputRichMessage(
                html='<p><a href="https://e.com/a">l</a> <b>b</b></p>',
            ),
            id="html",
        ),
        pytest.param(
            "blocks",
            InputRichMessage(html="<h2>T</h2><p>a</p>", is_rtl=True),
            InputRichMessage(
                blocks=[
                    {"type": "heading", "text": "T", "size": 2},
                    {"type": "paragraph", "text": "a"},
                ],
                is_rtl=True,
            ),
            id="blocks-other-fields-kept",
        ),
    ],
)
def test_html_field(rich, source, expected):
    method = process(send(source), rich=rich)

    assert method.rich_message == expected


@pytest.mark.parametrize("build", [send, edit, inline])
def test_rich_message_is_untouched_by_default(build):
    source = InputRichMessage(html="<div>a</div>")

    assert rich_message_of(process(build(source))) == source


@pytest.mark.parametrize("rich", [None, "html", "blocks"])
@pytest.mark.parametrize("rich_message", [MARKDOWN, BLOCKS])
def test_other_fields_are_untouched(rich, rich_message):
    method = process(send(rich_message), rich=rich)

    assert method.rich_message == rich_message


@pytest.mark.parametrize("build", [send, edit, inline])
def test_rich_message_is_processed_in_every_method(build, caplog):
    source = InputRichMessage(html="<div>a</div>")

    method = process(build(source), rich="html")

    assert rich_message_of(method).html == "<p>a</p>"
    assert not caplog.records


def warnings_of(caplog):
    return [r for r in caplog.records if r.levelno == logging.WARNING]


@pytest.mark.parametrize("build", [send, edit, inline])
@pytest.mark.parametrize("rich", ["html", "blocks"])
def test_warning_on_second_processing(build, rich, caplog):
    source = transform_rich("<div>a</div>")

    method = process(build(source), rich=rich)

    assert len(warnings_of(caplog)) == 1
    result = rich_message_of(method)
    assert (result.html is None) == (rich == "blocks")


def test_mark_survives_model_copy(caplog):
    source = transform_rich("<div>a</div>").model_copy(
        update={"is_rtl": True},
    )

    process(send(source), rich="html")

    assert len(warnings_of(caplog)) == 1


@pytest.mark.parametrize(
    ("rich", "source"),
    [
        pytest.param(None, transform_rich("a"), id="no-rich"),
        pytest.param(
            "html",
            transform_rich("a", mode="blocks"),
            id="blocks",
        ),
        pytest.param(
            "html",
            transform_rich("a").model_copy(update={"html": "<b>b</b>"}),
            id="replaced-html",
        ),
    ],
)
def test_no_warning(rich, source, caplog):
    process(send(source), rich=rich)

    assert not warnings_of(caplog)


@pytest.mark.parametrize("rich", [None, "html", "blocks"])
def test_ephemeral_text_uses_entities(rich):
    method = EditEphemeralMessageText(
        chat_id=1,
        receiver_user_id=2,
        ephemeral_message_id=3,
        text="<b>x</b>",
    )

    process_sulguk_default(method, rich=rich)

    assert method.text == "x"
    assert method.entities[0]["type"] == "bold"


@pytest.mark.parametrize("rich", [None, "html"])
def test_ephemeral_rich_message_keeps_no_text(rich):
    method = EditEphemeralMessageText(
        chat_id=1,
        receiver_user_id=2,
        ephemeral_message_id=3,
        rich_message=InputRichMessage(html="<div>a</div>"),
    )

    process_sulguk_default(method, rich=rich)

    assert method.text is None
    assert method.parse_mode is None
    assert method.rich_message.html == ("<p>a</p>" if rich else "<div>a</div>")


def test_plain_message_still_uses_entities():
    method = SendMessage(chat_id=1, text="<b>x</b>", parse_mode="sulguk")

    process(method, rich="html")

    assert method.text == "x"
    assert method.entities[0]["type"] == "bold"


@pytest.mark.parametrize("rich", ["xml", True])
def test_unknown_rich_format(rich):
    with pytest.raises(ValueError, match="Unknown rich mode"):
        AiogramSulgukMiddleware(rich=rich)


@pytest.mark.parametrize("rich", ["html", "blocks"])
def test_rich_requires_new_aiogram(monkeypatch, rich):
    monkeypatch.delattr(aiogram.methods, "SendRichMessage")

    with pytest.raises(ImportError, match="aiogram>=3.31"):
        AiogramSulgukMiddleware(rich=rich)


def process_sulguk_default(method, **kwargs):
    """Bot with ``parse_mode=sulguk`` by default, as in real projects."""

    async def make_request(bot, method):
        return method

    middleware = AiogramSulgukMiddleware(base_url=BASE, **kwargs)
    bot = SimpleNamespace(
        default=SimpleNamespace(parse_mode=SULGUK_PARSE_MODE),
    )
    asyncio.run(middleware(make_request, bot, method))
    return method


@pytest.mark.parametrize("rich", [None, "html", "blocks"])
def test_edit_rich_message_keeps_no_text_and_parse_mode(rich):
    method = process_sulguk_default(
        edit(InputRichMessage(html="<p>hi</p>")),
        rich=rich,
    )

    assert method.text is None
    assert method.entities is None
    assert method.parse_mode is None


def test_edit_rich_message_untouched_without_marker():
    source = InputRichMessage(html="<div>a</div>")

    method = process_sulguk_default(edit(source), rich=None)

    assert method.rich_message == source


def test_edit_text_still_uses_entities():
    method = EditMessageText(
        chat_id=1,
        message_id=2,
        text="<b>x</b>",
    )

    process_sulguk_default(method, rich="html")

    assert method.text == "x"
    assert method.entities[0]["type"] == "bold"
    assert method.parse_mode is None
