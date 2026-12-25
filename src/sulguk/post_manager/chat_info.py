from logging import getLogger

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import ChatFullInfo

from .exceptions import ChatNotFoundError

logger = getLogger(__name__)


async def get_chat(bot: Bot, chat_id: str | int) -> ChatFullInfo:
    try:
        return await bot.get_chat(chat_id)
    except TelegramBadRequest as e:
        if "chat not found" in e.message:
            logger.error("Chat %s not found", chat_id)
            raise ChatNotFoundError from e
        raise
