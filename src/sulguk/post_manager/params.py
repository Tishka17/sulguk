from argparse import ArgumentParser
from dataclasses import dataclass
from typing import Literal

from sulguk.data import RICH_MODES, RichMode
from .links import Link, parse_link


@dataclass
class SendArgs:
    command: Literal["send"]
    mode: Literal["poll", "getChat"]
    destination: Link
    file: list[str]
    base_url: str | None
    rich: RichMode | None


@dataclass
class EditArgs:
    command: Literal["edit"]
    destination: Link
    file: str
    base_url: str | None
    rich: RichMode | None


def init_parser() -> ArgumentParser:
    root = ArgumentParser(prog="Sulguk message manager")
    subparsers = root.add_subparsers(dest="command", required=True)
    sender = subparsers.add_parser("send")
    editor = subparsers.add_parser("edit")
    for parser in (sender, editor):
        parser.add_argument("destination", type=parse_link)
        parser.add_argument("--base-url")
        parser.add_argument(
            "--rich",
            nargs="?",
            choices=RICH_MODES,
            const="html",
            help="Use rich messages for all files (default mode: html)",
        )
    sender.add_argument(
        "file",
        nargs="+",
    )
    sender.add_argument(
        "-m",
        "--mode",
        choices=["poll", "getChat"],
        default="poll",
    )
    editor.add_argument("file")
    return root


def parse_args(argv: list[str] | None = None) -> SendArgs | EditArgs:
    args = init_parser().parse_args(argv)
    if args.command == "send":
        return SendArgs(
            command="send",
            mode=args.mode,
            destination=args.destination,
            file=args.file,
            base_url=args.base_url,
            rich=args.rich,
        )
    return EditArgs(
        command="edit",
        destination=args.destination,
        file=args.file,
        base_url=args.base_url,
        rich=args.rich,
    )
