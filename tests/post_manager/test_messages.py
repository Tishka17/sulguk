import asyncio
from unittest.mock import AsyncMock

import pytest
from aiogram import Bot
from aiogram.types import Chat, ChatFullInfo, Message, MessageOriginChannel

from sulguk import transform_rich
from sulguk.post_manager.editor import edit
from sulguk.post_manager.params import parse_args
from sulguk.post_manager.sender import (
    get_linked_message,
    is_linked_message,
    send,
)

CHANNEL = Chat(id=1, type="channel", username="channel")
GROUP = Chat(id=2, type="supergroup")
HTML = '<a href="post">Post</a>'
BASE = "https://example.com/"


@pytest.fixture
def bot():
    bot = AsyncMock(spec=Bot)
    bot.get_chat.return_value = ChatFullInfo.model_construct(
        id=CHANNEL.id, username=CHANNEL.username, linked_chat_id=GROUP.id,
    )
    return bot


@pytest.fixture
def post(tmp_path):
    path = tmp_path / "post.html"
    path.write_text(HTML)
    return str(path)


def test_rich_default():
    args = parse_args(["send", "@channel", "post.html", "--rich"])
    assert args.rich == "html"


def test_send_text(bot, post):
    args = parse_args(["send", "@channel", post])
    asyncio.run(send(bot, args))
    assert bot.send_message.await_args.kwargs["text"] == "Post"


@pytest.mark.parametrize("mode", ["html", "blocks"])
def test_send_rich(bot, post, tmp_path, monkeypatch, mode):
    comment = tmp_path / "comment.html"
    comment.write_text("Comment")
    linked = Message(message_id=34, date=1, chat=GROUP)
    lookup = AsyncMock(return_value=linked)
    monkeypatch.setitem(get_linked_message, "poll", lookup)
    args = parse_args([
        "send", "@channel", post, str(comment),
        "--rich", mode, "--base-url", BASE,
    ])
    asyncio.run(send(bot, args))

    sent, reply = bot.send_rich_message.await_args_list
    assert sent.kwargs["chat_id"] == CHANNEL.id
    assert sent.kwargs["rich_message"] == transform_rich(HTML, mode, BASE)
    assert reply.kwargs["chat_id"] == GROUP.id
    assert reply.kwargs["reply_parameters"].message_id == linked.message_id
    assert reply.kwargs["rich_message"] == transform_rich("Comment", mode)


def test_edit_post(bot, post):
    args = parse_args(["edit", "https://t.me/channel/12", post])
    asyncio.run(edit(bot, args))
    data = bot.edit_message_text.await_args.kwargs
    assert (data["chat_id"], data["message_id"]) == (CHANNEL.id, 12)
    assert data["text"] == "Post"


def test_edit_rich_comment(bot, post):
    args = parse_args([
        "edit", "https://t.me/channel/12?comment=56", post, "--rich",
    ])
    asyncio.run(edit(bot, args))
    bot.edit_message_text.assert_awaited_once_with(
        chat_id=GROUP.id, message_id=56, rich_message=transform_rich(HTML),
    )


def test_linked_message():
    origin = MessageOriginChannel(date=1, chat=CHANNEL, message_id=12)
    linked = Message(message_id=34, date=1, chat=GROUP, forward_origin=origin)
    post = Message(message_id=12, date=1, chat=CHANNEL)
    assert is_linked_message(linked, post)
    other_post = Message(message_id=13, date=1, chat=CHANNEL)
    other_chat = Message(message_id=12, date=1, chat=GROUP)
    assert not is_linked_message(linked, other_post)
    assert not is_linked_message(linked, other_chat)
