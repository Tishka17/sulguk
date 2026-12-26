from dataclasses import dataclass, field
from typing import List

from sulguk.data import MessageEntity
from .canvas import Canvas, Position


@dataclass(slots=True)
class EntityRange:
    entity: MessageEntity
    end: Position

    def resolve(self) -> MessageEntity | None:
        length = self.end.offset - self.entity["offset"]
        if length > 0:
            return {**self.entity, "length": length}
        return None


@dataclass
class State:
    canvas: Canvas = field(default_factory=Canvas)
    ranges: List[EntityRange] = field(default_factory=list)

    @property
    def entities(self) -> List[MessageEntity]:
        return [entity for span in self.ranges if (entity := span.resolve())]
