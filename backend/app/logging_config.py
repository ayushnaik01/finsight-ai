"""Application logging setup.

Call :func:`configure_logging` once on startup, then use :func:`get_logger`
anywhere. Logs go to stdout so Render/Railway capture them automatically.
"""

from __future__ import annotations

import logging
import sys

from .config import get_settings

_configured = False


def configure_logging() -> None:
    global _configured
    if _configured:
        return

    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Quiet down chatty third-party loggers.
    for noisy in ("httpx", "httpcore", "urllib3", "yfinance", "sentence_transformers", "peewee"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
