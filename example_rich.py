import asyncio
import os

from aiogram import Bot

from sulguk import transform_rich

CHAT_ID = 1


async def main():
    with open("example.html") as f:
        raw_html = f.read()

    html_message = transform_rich(raw_html, mode="html")
    blocks_message = transform_rich(raw_html, mode="blocks")

    print("HTML:")
    print(html_message.html)
    print("Blocks:")
    for block in blocks_message.blocks:
        print(repr(block))
    print()

    bot = Bot(token=os.getenv("BOT_TOKEN"))

    await bot.send_rich_message(
        chat_id=CHAT_ID,
        rich_message=html_message,
    )

    await bot.send_rich_message(
        chat_id=CHAT_ID,
        rich_message=blocks_message,
    )

    await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
