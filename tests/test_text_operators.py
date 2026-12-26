import pytest

from sulguk import RenderResult, transform_html
from sulguk.data import MessageEntity


def bold(offset: int, length: int) -> MessageEntity:
    return MessageEntity(type="bold", offset=offset, length=length)


def italic(offset: int, length: int) -> MessageEntity:
    return MessageEntity(type="italic", offset=offset, length=length)


def test_cut_plain_text():
    result = RenderResult(text="Hello, world!", entities=[])

    assert result[7:12] == RenderResult(text="world", entities=[])


def test_cut_inside_entity_clips_entity():
    result = RenderResult(
        text="Hello, world!",
        entities=[bold(0, 13)],
    )

    part = result[3:8]

    assert part.text == "lo, w"
    assert part.entities == [bold(0, 5)]


def test_cut_clips_entities_on_both_sides():
    result = RenderResult(
        text="abcdefghij",
        entities=[bold(0, 5), italic(5, 5)],
    )

    part = result[3:7]

    assert part.text == "defg"
    assert part.entities == [bold(0, 2), italic(2, 2)]


def test_cut_drops_entities_outside_range():
    result = RenderResult(
        text="abcdef",
        entities=[bold(0, 2), italic(2, 4), bold(4, 6)],
    )

    assert result[2:4] == RenderResult(text="cd", entities=[italic(0, 2)])
    assert result[6:8] == RenderResult(text="", entities=[])
    assert result[:2].entities == [bold(0, 2)]


def test_cut_keeps_nested_entities_independent():
    result = RenderResult(
        text="abcdef",
        entities=[
            bold(0, 6),
            italic(1, 5),
            MessageEntity(
                type="text_link",
                offset=2,
                length=2,
                url="https://example.com",
            ),
        ],
    )

    part = result[2:5]

    assert part.text == "cde"
    assert part.entities == [
        bold(0, 3),
        italic(0, 3),
        MessageEntity(
            type="text_link",
            offset=0,
            length=2,
            url="https://example.com",
        ),
    ]


def test_cut_preserves_optional_entity_fields():
    result = RenderResult(
        text="click 22:45",
        entities=[
            MessageEntity(
                type="text_link",
                offset=0,
                length=5,
                url="https://example.com",
            ),
            MessageEntity(
                type="date_time",
                offset=6,
                length=5,
                unix_time=1647531900,
                date_time_format="wDT",
            ),
        ],
    )

    part = result[2:9]

    assert part.text == "ick 22:"
    assert part.entities == [
        MessageEntity(
            type="text_link",
            offset=0,
            length=3,
            url="https://example.com",
        ),
        MessageEntity(
            type="date_time",
            offset=4,
            length=3,
            unix_time=1647531900,
            date_time_format="wDT",
        ),
    ]
    assert set(part.entities[0]) == {"type", "offset", "length", "url"}
    assert "user" not in part.entities[0]


def test_cut_open_slices_and_negative_indices():
    result = RenderResult(
        text="abcdefghij",
        entities=[bold(4, 4)],
    )

    assert result[:].text == "abcdefghij"
    assert result[:].entities == [bold(4, 4)]
    assert result[:5] == RenderResult(
        text="abcde",
        entities=[bold(4, 1)],
    )
    assert result[5:] == RenderResult(
        text="fghij",
        entities=[bold(0, 3)],
    )
    assert result[-5:-1].text == "fghi"
    assert result[-5:-1].entities == [bold(0, 3)]


def test_cut_empty_and_out_of_range_slices():
    result = RenderResult(
        text="abc",
        entities=[bold(0, 3)],
    )

    assert result[1:1] == RenderResult(text="", entities=[])
    assert result[2:1] == RenderResult(text="", entities=[])
    assert result[10:] == RenderResult(text="", entities=[])
    assert result[:-10] == RenderResult(text="", entities=[])


def test_cut_uses_utf16_entity_offsets():
    result = RenderResult(
        text="😀ab😀cd",
        entities=[bold(2, 2), italic(6, 2)],
    )

    part = result[1:5]

    assert part.text == "ab😀c"
    assert part.entities == [bold(0, 2), italic(4, 1)]


def test_cut_rejects_non_slice_and_step():
    result = RenderResult(text="abc", entities=[])

    with pytest.raises(TypeError):
        result[0]

    with pytest.raises(ValueError, match="step"):
        result[::2]

    with pytest.raises(ValueError, match="step"):
        result[::-1]


def test_cut_does_not_mutate_original():
    original_entities = [bold(0, 5)]
    result = RenderResult(text="Hello, world!", entities=original_entities)

    part = result[1:4]

    assert result == RenderResult(
        text="Hello, world!",
        entities=[bold(0, 5)],
    )
    assert result.entities is original_entities
    assert result.entities[0] is original_entities[0]
    assert part.entities[0] is not result.entities[0]


def test_concat_shifts_second_part_entities():
    first = RenderResult(text="Hello, ", entities=[bold(0, 5)])
    second = RenderResult(text="world!", entities=[italic(0, 6)])

    combined = first + second

    assert combined == RenderResult(
        text="Hello, world!",
        entities=[bold(0, 5), italic(7, 6)],
    )
    assert first == RenderResult(text="Hello, ", entities=[bold(0, 5)])
    assert second == RenderResult(text="world!", entities=[italic(0, 6)])


def test_concat_uses_utf16_length_for_shift():
    first = RenderResult(text="😀", entities=[bold(0, 2)])
    second = RenderResult(text="ab", entities=[italic(0, 2)])

    combined = first + second

    assert combined == RenderResult(
        text="😀ab",
        entities=[bold(0, 2), italic(2, 2)],
    )


def test_concat_preserves_entity_fields_and_order():
    first = RenderResult(
        text="a ",
        entities=[
            MessageEntity(
                type="custom_emoji",
                offset=0,
                length=1,
                custom_emoji_id="5368324170671202286",
            ),
        ],
    )
    second = RenderResult(
        text="code",
        entities=[
            MessageEntity(
                type="pre",
                offset=0,
                length=4,
                language="python",
            ),
            bold(0, 4),
        ],
    )

    combined = first.concat(second)

    assert combined.entities == [
        MessageEntity(
            type="custom_emoji",
            offset=0,
            length=1,
            custom_emoji_id="5368324170671202286",
        ),
        MessageEntity(
            type="pre",
            offset=2,
            length=4,
            language="python",
        ),
        bold(2, 4),
    ]
    assert "language" not in combined.entities[0]


def test_concat_with_empty_results():
    result = RenderResult(text="abc", entities=[bold(0, 3)])
    empty = RenderResult(text="", entities=[])

    assert result + empty == result
    assert empty + result == result
    assert empty + empty == empty


def test_concat_is_associative():
    first = RenderResult(text="a", entities=[bold(0, 1)])
    second = RenderResult(text="😀", entities=[italic(0, 2)])
    third = RenderResult(text="c", entities=[bold(0, 1)])

    assert (first + second) + third == first + (second + third)


def test_concat_rejects_non_render_result():
    result = RenderResult(text="abc", entities=[])

    with pytest.raises(TypeError):
        result + "def"

    with pytest.raises(TypeError):
        result.concat("def")


def test_concat_does_not_mutate_operands():
    first_entities = [bold(0, 1)]
    second_entities = [italic(0, 1)]
    first = RenderResult(text="a", entities=first_entities)
    second = RenderResult(text="b", entities=second_entities)

    combined = first + second

    assert first.entities is first_entities
    assert second.entities is second_entities
    assert first.entities == [bold(0, 1)]
    assert second.entities == [italic(0, 1)]
    assert combined.entities[0] is not first.entities[0]
    assert combined.entities[1] is not second.entities[0]


def test_cut_and_concat_restore_html_formatting():
    result = transform_html("<b>Hello</b>, <i>world</i>!")
    assert result.text == "Hello, world!"

    first = result[:7]
    second = result[7:]

    assert first == RenderResult(
        text="Hello, ",
        entities=[bold(0, 5)],
    )
    assert second == RenderResult(
        text="world!",
        entities=[italic(0, 5)],
    )
    assert first + second == result


def test_cut_inside_html_entity_then_concat():
    result = transform_html("<b>Hello</b>, <i>world</i>!")

    first = result[:3]
    second = result[3:]

    assert first == RenderResult(
        text="Hel",
        entities=[bold(0, 3)],
    )
    assert second == RenderResult(
        text="lo, world!",
        entities=[bold(0, 2), italic(4, 5)],
    )
    assert (first + second).text == result.text
    assert (first + second).entities == [
        bold(0, 3),
        bold(3, 2),
        italic(7, 5),
    ]


def test_html_operators_handle_emoji():
    result = transform_html("<b>😀ab</b> <i>cd</i>")
    assert result.text == "😀ab cd"
    assert result.entities == [bold(0, 4), italic(5, 2)]

    part = result[1:6]

    assert part.text == "ab cd"
    assert part.entities == [bold(0, 2), italic(3, 2)]
