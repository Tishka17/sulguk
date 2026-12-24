from typing import TYPE_CHECKING, Optional

from sulguk.data import RICH_MODES, RichMode
from .blocks import html_to_blocks
from .html import NormalizedHtml, normalize_html

if TYPE_CHECKING:
    from aiogram.types import InputRichMessage

RICH_MIN_AIOGRAM = "3.31"
AIOGRAM_REQUIRED = (
    "Rich messages are not supported by the installed aiogram, "
    f"aiogram>={RICH_MIN_AIOGRAM} is required"
)


def transform_rich(
    raw_html: Optional[str],
    mode: RichMode = "html",
    base_url: Optional[str] = None,
    strict: bool = False,
) -> "InputRichMessage":
    """Convert HTML into ``InputRichMessage``.

    :param raw_html: sulguk-flavoured HTML
    :param mode: ``"html"`` normalizes HTML for the ``html`` field,
        ``"blocks"`` converts it to the ``blocks`` field
    :param base_url: base for relative links
    :param strict: fail on malformed HTML

    Do not use it together with ``AiogramSulgukMiddleware(rich=...)``:
    the middleware would process the ``html`` field once more.
    """
    if mode not in RICH_MODES:
        raise ValueError(
            f"Unknown rich mode: {mode!r}, expected one of {RICH_MODES}",
        )
    try:
        from aiogram.types import InputRichMessage
    except ImportError as e:
        raise ImportError(AIOGRAM_REQUIRED) from e

    if mode == "blocks":
        return InputRichMessage(
            blocks=html_to_blocks(raw_html, base_url, strict),
        )
    html = NormalizedHtml(normalize_html(raw_html, base_url, strict))
    # the constructor would turn the mark into a plain str, model_copy
    # keeps it
    return InputRichMessage().model_copy(update={"html": html})
