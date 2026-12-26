import re
from dataclasses import dataclass
from typing import List, Optional, cast

from html5lib import HTMLParser, getTreeBuilder
from lxml import etree

from .data import MessageEntity
from .render.state import State
from .walker import Walker


def _utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _copy_entity(entity: MessageEntity) -> MessageEntity:
    return cast(MessageEntity, {**entity})


def _slice_entities(
    entities: List[MessageEntity],
    start: int,
    stop: int,
) -> List[MessageEntity]:
    result: List[MessageEntity] = []
    for entity in entities:
        entity_start = entity.get("offset", 0)
        entity_stop = entity_start + entity.get("length", 0)
        new_start = max(entity_start, start)
        new_stop = min(entity_stop, stop)
        if new_start < new_stop:
            result.append(
                cast(
                    MessageEntity,
                    {
                        **entity,
                        "offset": new_start - start,
                        "length": new_stop - new_start,
                    },
                ),
            )
    return result


def _shift_entities(
    entities: List[MessageEntity],
    offset: int,
) -> List[MessageEntity]:
    return [
        cast(
            MessageEntity,
            {**entity, "offset": entity.get("offset", 0) + offset},
        )
        for entity in entities
    ]


@dataclass
class RenderResult:
    text: str
    entities: List[MessageEntity]

    def cut(
        self,
        start: Optional[int] = None,
        stop: Optional[int] = None,
    ) -> "RenderResult":
        start_index, stop_index, _ = slice(start, stop).indices(len(self.text))
        if start_index >= stop_index:
            return RenderResult(text="", entities=[])
        utf16_start = _utf16_len(self.text[:start_index])
        utf16_stop = _utf16_len(self.text[:stop_index])
        return RenderResult(
            text=self.text[start_index:stop_index],
            entities=_slice_entities(
                self.entities,
                utf16_start,
                utf16_stop,
            ),
        )

    def concat(self, other: "RenderResult") -> "RenderResult":
        if not isinstance(other, RenderResult):
            raise TypeError(
                "RenderResult can only be concatenated with RenderResult, "
                f"not {type(other).__name__}",
            )
        offset = _utf16_len(self.text)
        entities = [_copy_entity(entity) for entity in self.entities]
        entities.extend(_shift_entities(other.entities, offset))
        return RenderResult(text=self.text + other.text, entities=entities)

    def __getitem__(self, item: object) -> "RenderResult":
        if not isinstance(item, slice):
            raise TypeError(
                "RenderResult indices must be slices, "
                f"not {type(item).__name__}",
            )
        if item.step not in (None, 1):
            raise ValueError("RenderResult slicing does not support step")
        return self.cut(item.start, item.stop)

    def __add__(self, other: object) -> "RenderResult":
        if not isinstance(other, RenderResult):
            return NotImplemented
        return self.concat(other)


_SELF_CLOSING_CUSTOM = re.compile(r"<(tg-map)\b([^<>]*?)\s*/>", re.IGNORECASE)


def parse_html(raw_html: str, strict: bool = False):
    # HTML5 parsers ignore "/>" on unknown elements, so <tg-map .../> from
    # Telegram docs would swallow all the following siblings
    raw_html = _SELF_CLOSING_CUSTOM.sub(r"<\1\2></\1>", raw_html)
    parser = HTMLParser(
        getTreeBuilder("lxml"),
        strict=strict,
        namespaceHTMLElements=False,
    )
    doc = parser.parse(raw_html)
    # comments go away, the text after a comment (its tail) stays
    etree.strip_tags(doc, etree.Comment)
    return doc


def transform_html(
    raw_html: Optional[str],
    base_url: Optional[str] = None,
    strict: bool = False,
) -> RenderResult:
    if raw_html is None or raw_html.strip() == "":
        return RenderResult(text="", entities=[])

    doc = parse_html(raw_html, strict=strict)
    root = Walker(base_url).walk(doc)
    state = State()
    root.render(state)
    return RenderResult(text=state.canvas.text, entities=state.entities)
