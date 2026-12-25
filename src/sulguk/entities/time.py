from dataclasses import dataclass
from typing import Optional

from sulguk.data import MessageEntity
from .base import DecoratedEntity


@dataclass
class DateTime(DecoratedEntity):
    unix_time: int = 0
    date_time_format: Optional[str] = None

    def _get_entity(
        self,
        offset: int,
        length: int,
    ) -> Optional[MessageEntity]:
        if not length:
            return None
        entity = MessageEntity(
            type="date_time",
            offset=offset,
            length=length,
            unix_time=self.unix_time,
        )
        if self.date_time_format:
            entity["date_time_format"] = self.date_time_format
        return entity
