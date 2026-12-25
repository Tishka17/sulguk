from dataclasses import dataclass
from typing import List, Optional

from sulguk.data import MessageEntity
from sulguk.render import State, TextMode
from sulguk.render.canvas import NORMAL_SPACES
from .base import DecoratedEntity, Entity, Group
from .no_contents import NewLine
from .text import Text


@dataclass
class Link(DecoratedEntity):
    url: Optional[str] = None

    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(
            type="text_link",
            url=self.url,
            offset=offset,
            length=length,
        )


@dataclass
class Bold(DecoratedEntity):
    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(type="bold", offset=offset, length=length)


@dataclass
class Italic(DecoratedEntity):
    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(type="italic", offset=offset, length=length)


@dataclass
class Underline(DecoratedEntity):
    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(type="underline", offset=offset, length=length)


@dataclass
class Strikethrough(DecoratedEntity):
    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(
            type="strikethrough",
            offset=offset,
            length=length,
        )


@dataclass
class Spoiler(DecoratedEntity):
    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(type="spoiler", offset=offset, length=length)


@dataclass
class Code(DecoratedEntity):
    language: Optional[str] = None

    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        return MessageEntity(
            type="code",
            offset=offset,
            length=length,
        )


@dataclass
class Uppercase(Group):
    def render(self, state: State) -> None:
        transform = state.canvas.text_transformation
        state.canvas.text_transformation = lambda s: s.upper()
        super().render(state)
        state.canvas.text_transformation = transform


@dataclass
class Quote(Group):
    def render(self, state: State) -> None:
        state.canvas.add_text("“")
        super().render(state)
        state.canvas.add_text("”")


@dataclass
class Blockquote(DecoratedEntity):
    expandable: bool = False

    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        if self.expandable:
            type_entity = "expandable_blockquote"
        else:
            type_entity = "blockquote"
        return MessageEntity(type=type_entity, offset=offset, length=length)


def _count_placeholder_br(entities: List[Entity]) -> int:
    count = 0
    for entity in entities:
        if isinstance(entity, NewLine):
            count += 1
        elif isinstance(entity, Text):
            if entity.text and NORMAL_SPACES.fullmatch(entity.text) is None:
                return -1
        elif (
            isinstance(entity, Group)
            and not entity.block
            and not isinstance(entity, Quote)
        ):
            nested = _count_placeholder_br(entity.entities)
            if nested == -1:
                return -1
            count += nested
        else:
            return -1
        if count > 1:
            return -1
    return count


@dataclass
class Paragraph(Group):
    block: bool = True

    def render(self, state: State) -> None:
        if (
            state.canvas.text_mode is TextMode.NORMAL
            and _count_placeholder_br(self.entities) == 1
        ):
            # Editors like QuillJS emit <p><br></p> for an empty paragraph.
            state.canvas.add_placeholder_line()
            return
        state.canvas.add_empty_line()
        super().render(state)
        state.canvas.add_empty_line()

    def render_list_start(self, state: State) -> bool:
        for child in self.entities:
            child.render(state)
        return any(not child.is_whitespace_only() for child in self.entities)


@dataclass
class Pre(DecoratedEntity):
    block: bool = True
    language: Optional[str] = None

    def render(self, state: State) -> None:
        text_mode = state.canvas.text_mode
        state.canvas.add_empty_line()
        state.canvas.text_mode = TextMode.PRE
        super().render(state)
        state.canvas.text_mode = text_mode
        state.canvas.add_empty_line()

    def _get_language(self):
        if self.language:
            return self.language
        if len(self.entities) != 1:
            return None
        nested = self.entities[0]
        if not isinstance(nested, Code):
            return None
        return nested.language

    def _get_entity(self, offset: int, length: int) -> MessageEntity:
        entity = MessageEntity(
            type="pre",
            offset=offset,
            length=length,
        )
        if language := self._get_language():
            entity["language"] = language
        return entity
