Sulguk - HTML to telegram entities converter
================================================


[![PyPI version](https://badge.fury.io/py/sulguk.svg)](https://badge.fury.io/py/sulguk)
[![downloads](https://img.shields.io/pypi/dm/sulguk.svg)](https://pypistats.org/packages/sulguk)
[![license](https://img.shields.io/github/license/reagento/sulguk.svg)](https://github.com/reagento/sulguk/blob/master/LICENSE)


Need to deliver formatted content to your bot clients?
Having a hangover after trying to fit HTML into telegram?
Beautifulsoup is too complicated and not helping with messages?

Try `sulguk` (술국, a hangover soup) - [delivered since 1800s](https://en.wikipedia.org/wiki/Food_delivery).

## Problem

Telegram supports `parse_mode="html"`, but:

* Telegram processes spaces and new lines incorrectly. So we cannot format HTML source for more readability.
* Amount of supported tags is very low 
* It does not ignore additional attributes in supported tags.

Let's imagine we have HTML like this:

```html
<b>This is a demo of <a href="https://github.com/reagento/sulguk">Sulguk</a></b>

  <u>Underlined</u>
  <i>Italic</i>
  <b>Bold</b>
```

This is how it is rendered in browser (expected behavior):

![](https://github.com/reagento/sulguk/blob/master/images/problem_browser.png?raw=True)

But this is how it is rendered in Telegram with `parse_mode="html"`:

![](https://github.com/reagento/sulguk/blob/master/images/problem_telegram.png?raw=True)

To solve this we can convert HTML to telegram entities with `sulguk`. So that's how it looks now:

![](https://github.com/reagento/sulguk/blob/master/images/problem_sulguk.png?raw=True)

## Example

1. Create your nice HTML:

```html

<ol start="10">
    <li>some item</li>
    <li>other item</li>
</ol>
<p>Some <b>text</b> in a paragraph</p>
```

2. Convert it into text and entities

```python
result = transform_html(raw_html)
```

3. Send it to telegram.

Depending on your library you may need to convert entities from dict into
proper type

```python
await bot.send_message(
    chat_id=CHAT_ID,
    text=result.text,
    entities=result.entities,
)
```

## Example for aiogram users

1. Add `SulgukMiddleware` to your bot

```python
from sulguk import AiogramSulgukMiddleware

bot.session.middleware(AiogramSulgukMiddleware())
```

2. Create your nice HTML:

```html

<ol start="10">
    <li>some item</li>
    <li>other item</li>
</ol>
<p>Some <b>text</b> in a paragraph</p>
```

3. Send it using `sulguk` as a `parse_mode`:

```python
from sulguk import SULGUK_PARSE_MODE

await bot.send_message(
    chat_id=CHAT_ID,
    text=raw_html,
    parse_mode=SULGUK_PARSE_MODE,
)
```

## Text operators

`RenderResult` supports slicing and concatenation while keeping Telegram
entities consistent:

```python
from sulguk import transform_html

result = transform_html("<b>Hello</b>, <i>world</i>!")

first = result[:3]       # "Hel", the bold entity is clipped to 3 chars
second = result[3:]      # "lo, world!", entities are recalculated
combined = first + second  # "Hello, world!" with the same formatting
```

* `result[start:stop]` or `result.cut(start, stop)` returns a new
  `RenderResult` with the sliced text. Entities crossing the cut borders are
  clipped, and entities outside the slice are dropped. Indices are Python
  string indices; entity offsets and lengths are recalculated in UTF-16 code
  units. Only slices with step `1` (or no step) are supported.
* `first + second` or `first.concat(second)` returns a new `RenderResult` with
  the joined text. Offsets of entities from the second part are shifted by the
  UTF-16 length of the first part's text.

Operators never mutate their operands.

## Rich messages (Bot API 10.1+)

`transform_rich` makes an `InputRichMessage` for
[`sendRichMessage`](https://core.telegram.org/bots/api#rich-message-formatting-options)
from the HTML (aiogram 3.31+):

```python
from sulguk import transform_rich

await bot.send_rich_message(
    chat_id=CHAT_ID,
    rich_message=transform_rich(raw_html, mode="html"),
)
```

* `mode="html"` (default) - normalizes HTML to Telegram rich HTML
* `mode="blocks"` - converts HTML to `InputRichBlock*` structures

Alternatively, let the middleware process every rich message. Do not combine it
with `transform_rich`:

```python
bot.session.middleware(AiogramSulgukMiddleware(rich="blocks"))  # or "html"
```

## Supported tags:

For all supported tags unknown attributes are ignored as well as unknown classes.
Unsupported tags are raising an error. 

#### Standard telegram tags (with some changes):
* `<a>` - a hyperlink with `href` attribute 
* `<b>`, `<strong>` - a bold text
* `<i>`, `<em>` - an italic text
* `<s>`, `<strike>`, `<del>` - a strikethrough text
* `<u>`, `<ins>` - an underlined text
* `<span>` - an inline element with optional attribute `class="tg-spoiler"` to make a spoiler
* `<tg-spoiler>` - a telegram spoiler
* `<pre>` with optional `class="language-<name>"` - a preformatted block with code. `<name>` will be sent as a language attribute in telegram.
* `<code>` - an inline preformatted element. 
* `<details>` - rendered as an expandable blockquote
* `<summary>` - treated as a paragraph, typically used as first child of `<details>` for the heading
* `<tg-time unix="1647531900" format="wDT">...</tg-time>` - a date-time entity with optional `format` (`r`, `w`, `d`, `D`, `t`, `T` combinations)

**Note:** In standard Telegram HTML you can set a preformatted text language nesting `<code class="language-<name>">` in `<pre>` tag. This works when it is an only child. But any additional symbol outside of `<code>` breaks it.
The same behavior is supported in sulguk. Otherwise, you can set the language on `<pre>` tag itself.

#### Additional tags:
* `<br/>` - new line
* `<hr/>` - horizontal line
* `<wbr/>` - word break opportunity
* `<ul>` - unordered list
* `<ol>` - ordered list with optional attributes
    * `reversed` - to reverse numbers order
    * `type` (`1`/`a`/`A`/`i`/`I`) - to set numbering style
    * `start` - to set starting number
* `<li>` - list item, with optional  `value` attribute to change number. Nested lists have
  indentation
* `<div>` - a block (not inline) element
* `<p>` - a paragraph, emphasized with empty lines
* `<q>` - a quoted text
* `<blockquote>` - a block quote. Like a paragraph with indentation
* `<blockquote expandable>` - a block quote with expandable
* `<h1>`-`<h6>` - text headers, styled using available telegram options
* `<cite>`, `<var>` - italic
* `<progress>`, `<meter>` are rendered using emoji (🟩🟩🟩🟨⬜️⬜️)
* `<kbd>`, `<samp>` - preformatted text
* `<img>` - as a link with picture emoji before. `alt` text is used if provided.
* `<tt>` - as italic text
* `<input>` - as symbols ✅⬜️(checkbox), 🔘⚪️(radio) or `_______`/value in other cases
* `<time datetime="2024-01-01T12:00:00Z">` - converts an ISO 8601 datetime to a date-time entity, optional `format` attribute is supported

#### Tags which are treated as block elements (like `<div>`):
`<footer>`, `<header>`, `<main>`, `<nav>`, `<section>`

#### Tags which are treated as inline elements (like `<span>`):
`<html>`, `<body>`, `<output>`, `<data>`

#### Tags which contents is ignored:

`<head>`, `<link>`, `<meta>`, `<noscript>`, `<script>`, `<style>`, `<template>`, `<title>`


## Command line utility for channel management

1. Install with addons
```shell
pip install 'sulguk[cli]'
```

2. Set environment variable `BOT_TOKEN`

```shell
export BOT_TOKEN="your telegram token"
```

3. Send HTML file as a message to your channel. Additional files will be sent as comments to the first one. You can provide a channel name or a public link

```shell
sulguk send @chat_id file.html
```

4. If you want to, edit using the link from shell or from your tg client. Edition of comments is supported as well.

```shell
sulguk edit 'https://t.me/channel/1?comment=42' file.html
```

### Rich posts and comments

Add `--rich` after the filenames to send or edit a rich message.
`--rich` and `--rich html` use Telegram rich HTML. Use `--rich blocks` to
convert the same HTML files to blocks. The selected mode applies to the post
and all its comments. Without `--rich`, the CLI sends text with entities.

```shell
sulguk send @channel post.html comment.html --rich
sulguk send @channel post.html --rich blocks --base-url https://example.com/
sulguk edit 'https://t.me/channel/1?comment=42' comment.html --rich html
```
