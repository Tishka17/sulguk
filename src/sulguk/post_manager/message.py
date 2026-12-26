from dataclasses import dataclass

from aiogram.types import InputRichMessage, MessageEntity

from sulguk import transform_html, transform_rich
from .file import load_file
from .params import EditArgs, SendArgs


@dataclass(frozen=True)
class TextMessage:
    text: str
    entities: list[MessageEntity]


def load_message(
    filename: str,
    args: SendArgs | EditArgs,
) -> TextMessage | InputRichMessage:
    html = load_file(filename)
    if args.rich is not None:
        return transform_rich(html, mode=args.rich, base_url=args.base_url)

    result = transform_html(html, base_url=args.base_url)
    return TextMessage(
        text=result.text,
        entities=[MessageEntity.model_validate(e) for e in result.entities],
    )
