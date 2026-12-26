import re
from dataclasses import dataclass
from enum import Enum, auto


class State(Enum):
    START = auto()
    NEW_LINE = auto()
    EMPTY_LINE = auto()
    SPACE = auto()
    IN_TEXT = auto()


class TextMode(Enum):
    NORMAL = auto()
    PRE = auto()


# carriage return, line feed, tab and space
NORMAL_SPACES = re.compile("[\x0d\x0a\x09\x20]+")
NORMAL_SPACES_START = re.compile("^[\x0d\x0a\x09\x20]+")


def fix_text_normal(text: str, trim_start: bool) -> str:
    if trim_start:
        text = NORMAL_SPACES_START.sub("", text)
    text = " ".join(NORMAL_SPACES.split(text))
    return text


def fix_text_pre(text: str, trim_start: bool) -> str:
    if trim_start and text.startswith("\n"):
        text = text[1:]
    return text


@dataclass(slots=True)
class Position:
    offset: int


class Canvas:
    def __init__(self):
        self.text = ""
        self.size = 0
        self._position: Position | None = None
        self._at_paragraph_start = False
        self.indent = 0
        self.state = State.START
        self.text_mode = TextMode.NORMAL
        self.text_transformation = None

    @property
    def position(self) -> Position:
        """Spans at the same UTF-16 offset share a position until we append."""
        if self._position is None:
            self._position = Position(self.size)
        return self._position

    def _trim_last_space(self):
        if self.state is State.SPACE:
            self._trim_last_whitespace()

    def _trim_last_whitespace(self):
        self.text = self.text[:-1]
        self.size -= 1
        if self._position is not None:
            self._position.offset = self.size

    def _add_text_raw(self, text: str):
        self._position = None
        self.text += text
        self.size += len(text.encode("utf-16-le")) // 2

    def _add_indent(self):
        if self.state not in (State.START, State.NEW_LINE, State.EMPTY_LINE):
            return
        if not self.indent:
            return
        self._add_text_raw("\xa0" * self.indent)

    def add_space(self):
        if not self.text:
            return
        if self.state != State.IN_TEXT:
            return
        self._add_text_raw(" ")
        self.state = State.SPACE

    def add_new_line_soft(self):
        if self.state is State.START:
            return
        self._trim_last_space()
        if self.state in (State.NEW_LINE, State.EMPTY_LINE, State.START):
            return
        self._add_text_raw("\n")
        self.state = State.NEW_LINE

    def add_new_line(self):
        if self.state is State.START:
            return
        self._trim_last_space()
        self._add_text_raw("\n")
        self.state = State.NEW_LINE

    def add_empty_line(self, *, paragraph_start: bool = False):
        if self._at_paragraph_start and self.state is State.NEW_LINE:
            # The paragraph gap already accounts for one blank line.
            self._trim_last_whitespace()
            self.state = State.EMPTY_LINE
        self._at_paragraph_start = paragraph_start
        if self.state in (State.EMPTY_LINE, State.START):
            return
        elif self.state == State.NEW_LINE:
            self._add_text_raw("\n")
        else:
            self._trim_last_space()
            self._add_text_raw("\n\n")
        self.state = State.EMPTY_LINE

    def add_text(self, text):
        if self.text_transformation:
            text = self.text_transformation(text)
        if self.text_mode is TextMode.NORMAL:
            text = fix_text_normal(
                text=text,
                trim_start=self.state
                in (
                    State.START,
                    State.NEW_LINE,
                    State.EMPTY_LINE,
                    State.SPACE,
                ),
            )
        elif self.text_mode is TextMode.PRE:
            text = fix_text_pre(
                text=text,
                trim_start=self.state in (State.EMPTY_LINE,),
            )
        if not text:
            return
        self._at_paragraph_start = False
        self._add_indent()
        self._add_text_raw(text)
        if text.endswith(" "):
            self.state = State.SPACE
        elif text.endswith("\n"):
            self.state = State.NEW_LINE
        else:
            self.state = State.IN_TEXT
