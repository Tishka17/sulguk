import pytest

from sulguk import transform_html
from sulguk.data import MessageEntity

SPACES_SPAN_HTML = """
1    <span>2</span> <span>   3<span>    </span>    </span>
"""
SPACES_SPAN_PLAIN = "1 2 3 "

# 1 empty line, ignore empty paragraphs
PARAGRAPH_HTML = """
    <p>1</p>
    <p></p>
    <p></p>
    <p></p>
    <p>2</p>
"""
PARAGRAPH_PLAIN = "1\n\n2\n\n"

# empty line between each block
HEADERS_HTML = """
    <h1>1</h1>
    <h1>2</h1>
    <p>3</p>
"""
HEADERS_PLAIN = "1\n\n2\n\n3\n\n"

# br adds new line after/before empty
BR_HTML = """
<p>1</p><br/>2<br/><br/><br/>3<br/><br/><p>4</p>
"""
BR_PLAIN = "1\n\n\n2\n\n\n3\n\n\n4\n\n"

SPACES_HTML_1 = "1  1"
SPACES_PLAIN_1 = "1 1"
SPACES_HTML_2 = "2&nbsp;&nbsp;2"
SPACES_PLAIN_2 = "2\xa0\xa02"
SPACES_HTML_3 = "3 &nbsp; 3"
SPACES_PLAIN_3 = "3 \xa0 3"
SPACES_HTML_4 = "4 \n 4"
SPACES_PLAIN_4 = "4 4"

PRE_HTML = "1\n<pre>\n    2\n</pre>\n3"
PRE_PLAIN = "1\n\n    2\n\n3"
PRE_P_HTML = "<p>1</p>\n<pre>\n    2</pre>"
PRE_P_PLAIN = "1\n\n    2\n\n"

QUILL_HTML = (
    "<p><br></p>"
    "<p><strong>Предложение:</strong></p>"
    "<p><br></p>"
    "<p>провести ....</p>"
    "<p><br></p>"
    "<p><strong>Обоснование:</strong></p>"
    "<p><br></p>"
)
QUILL_PLAIN = "Предложение:\n\nпровести ....\n\nОбоснование:\n\n"


@pytest.mark.parametrize(
    "html, plain, name",
    [
        (SPACES_SPAN_HTML, SPACES_SPAN_PLAIN, "span"),
        (PARAGRAPH_HTML, PARAGRAPH_PLAIN, "p"),
        (HEADERS_HTML, HEADERS_PLAIN, "h"),
        (BR_HTML, BR_PLAIN, "br"),
        (SPACES_HTML_1, SPACES_PLAIN_1, "space1"),
        (SPACES_HTML_2, SPACES_PLAIN_2, "space2"),
        (SPACES_HTML_3, SPACES_PLAIN_3, "space3"),
        (SPACES_HTML_4, SPACES_PLAIN_4, "space4"),
        (PRE_HTML, PRE_PLAIN, "pre"),
        (PRE_P_HTML, PRE_P_PLAIN, "pre p"),
        (QUILL_HTML, QUILL_PLAIN, "quill"),
        ("<p>1</p><p><br></p><p>2</p>", "1\n\n2\n\n", "p br p"),
        (
            "<p>1</p><p><br></p><p><br></p><p>2</p>",
            "1\n\n\n2\n\n",
            "p br p repeated",
        ),
        (
            "<p>1</p><p> <strong><br></strong> </p><p>2</p>",
            "1\n\n2\n\n",
            "p formatted br p",
        ),
        ("<pre>a<p><br></p>b</pre>", "a\n\n\n\nb\n\n", "pre p br"),
        ("<p>1</p><p><br>2</p>", "1\n\n\n2\n\n", "p leading br with text"),
        ("<p>1<br></p><p>2</p>", "1\n\n2\n\n", "p trailing br with text"),
        (
            "<p>1</p><p>&nbsp;<br></p><p>2</p>",
            "1\n\n\xa0\n\n2\n\n",
            "p nbsp br",
        ),
        (
            "<p>1</p><p><br><br></p><p>2</p>",
            "1\n\n\n\n\n2\n\n",
            "p double br",
        ),
        ("<p>1</p><p><q><br></q></p><p>2</p>", "1\n\n“\n”\n\n2\n\n", "p q br"),
        (
            "<p>1</p><p><wbr><br></p><p>2</p>",
            "1\n\n\u200b\n\n2\n\n",
            "p wbr br",
        ),
        (
            "<p>1</p><p><strong>&nbsp;<br></strong></p><p>2</p>",
            "1\n\n\xa0\n\n2\n\n",
            "p formatted nbsp br",
        ),
    ],
)
def test_spaces(html, plain, name):
    result = transform_html(html)
    assert result.text == plain, (
        f"Expected text {plain!r}, but got {result.text!r}"
    )


def test_quill_entities():
    result = transform_html(QUILL_HTML)
    assert result.text == QUILL_PLAIN
    assert result.entities == [
        MessageEntity(type="bold", offset=0, length=12),
        MessageEntity(type="bold", offset=29, length=12),
    ]
