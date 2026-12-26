import pytest

from sulguk import transform_html
from sulguk.data import MessageEntity


def test_tg_time_with_format():
    result = transform_html(
        '<tg-time unix="1647531900" format="wDT">22:45 tomorrow</tg-time>',
    )

    assert result.text == "22:45 tomorrow"
    assert result.entities == [
        MessageEntity(
            type="date_time",
            offset=0,
            length=14,
            unix_time=1647531900,
            date_time_format="wDT",
        ),
    ]


def test_tg_time_without_format():
    result = transform_html(
        '<tg-time unix="1647531900">22:45</tg-time>',
    )

    assert result.text == "22:45"
    assert result.entities == [
        MessageEntity(
            type="date_time",
            offset=0,
            length=5,
            unix_time=1647531900,
        ),
    ]


@pytest.mark.parametrize(
    "html",
    [
        "<tg-time>plain</tg-time>",
        '<tg-time unix="">plain</tg-time>',
        '<tg-time unix="abc">plain</tg-time>',
    ],
)
def test_tg_time_without_valid_unix(html):
    result = transform_html(html)

    assert result.text == "plain"
    assert result.entities == []


@pytest.mark.parametrize(
    ("datetime_value", "expected_unix_time"),
    [
        ("2024-01-01", 1704067200),
        ("2024-01-01T12:00:00+03:00", 1704099600),
        ("2024-01-01T12:00:00Z", 1704110400),
        ("2024-01-01T12:00:00", 1704110400),
    ],
)
def test_time_datetime(datetime_value, expected_unix_time):
    result = transform_html(
        f'<time datetime="{datetime_value}">noon</time>',
    )

    assert result.text == "noon"
    assert result.entities == [
        MessageEntity(
            type="date_time",
            offset=0,
            length=4,
            unix_time=expected_unix_time,
        ),
    ]


def test_time_with_format():
    result = transform_html(
        '<time datetime="2024-01-01" format="D">Jan 1</time>',
    )

    assert result.text == "Jan 1"
    assert result.entities == [
        MessageEntity(
            type="date_time",
            offset=0,
            length=5,
            unix_time=1704067200,
            date_time_format="D",
        ),
    ]


@pytest.mark.parametrize(
    "html",
    [
        "<time>plain</time>",
        '<time datetime="">plain</time>',
        '<time datetime="not-a-date">plain</time>',
    ],
)
def test_time_without_valid_datetime(html):
    result = transform_html(html)

    assert result.text == "plain"
    assert result.entities == []


def test_time_utf16_offsets():
    result = transform_html('😀<tg-time unix="5">ok</tg-time>')

    assert result.text == "😀ok"
    assert result.entities == [
        MessageEntity(
            type="date_time",
            offset=2,
            length=2,
            unix_time=5,
        ),
    ]


def test_empty_time_produces_no_entity():
    result = transform_html('<tg-time unix="5"></tg-time>')

    assert result.text == ""
    assert result.entities == []


def test_nested_time_formatting():
    result = transform_html('<tg-time unix="5"><b>x</b></tg-time>')

    assert result.text == "x"
    assert result.entities == [
        MessageEntity(type="bold", offset=0, length=1),
        MessageEntity(
            type="date_time",
            offset=0,
            length=1,
            unix_time=5,
        ),
    ]
