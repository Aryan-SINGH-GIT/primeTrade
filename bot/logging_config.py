"""
logging_config.py
Configures structured logging for the trading bot.
Logs are written both to the console and to a rotating log file.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_configured = False


def get_logger(name: str = "trading_bot") -> logging.Logger:
    """
    Return a logger with the given name.
    On first call, configure handlers (file + console).
    """
    global _configured

    logger = logging.getLogger(name)

    if _configured:
        return logger

    logger.setLevel(logging.DEBUG)

    # ── ensure log directory exists ────────────────────────────────────────────
    os.makedirs(LOG_DIR, exist_ok=True)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # ── file handler (rotates at 5 MB, keeps 3 backups) ───────────────────────
    fh = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    # ── console handler ────────────────────────────────────────────────────────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(ch)

    _configured = True
    return logger
