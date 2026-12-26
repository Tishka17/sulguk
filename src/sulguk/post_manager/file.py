import logging

from .exceptions import ManagerError

logger = logging.getLogger(__name__)


def load_file(filename: str) -> str:
    try:
        with open(filename) as f:
            return f.read()
    except FileNotFoundError as e:
        logger.error("File `%s` not found", filename)
        raise ManagerError from e
