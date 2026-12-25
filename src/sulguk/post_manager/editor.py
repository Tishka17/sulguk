import logging

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InputRichMessage, LinkPreviewOptions

from .chat_info import get_chat
from .exceptions import LinkedMessageNotFoundError
from .message import load_message
from .params import EditArgs

logger = logging.getLogger(__name__)


async def edit(bot: Bot, args: EditArgs) -> None:
    chat = await get_chat(bot, args.destination.group_id)
    if not args.destination.post_id:
        raise ValueError("No post provided to edit")
    if args.destination.comment_id:
        chat_id = chat.linked_chat_id
        if chat_id is None:
            logger.error("Channel has no linked discussion group")
            raise LinkedMessageNotFoundError
        message_id = args.destination.comment_id
    else:
        chat_id = chat.id
        message_id = args.destination.post_id

    data = load_message(args.file, args)
    try:
        if isinstance(data, InputRichMessage):
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                rich_message=data,
            )
        else:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=data.text,
                entities=data.entities,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
    except TelegramBadRequest as e:
        if "message is not modified" in e.message:
            logger.debug("Nothing changed")
            return
        raise
