"""Unified colored console logging for DeepSuki-QSign."""
from __future__ import annotations

import ctypes
import logging
import os
import sys
import threading
import time

SUCCESS_LEVEL = 25
logging.addLevelName(SUCCESS_LEVEL, "SUCCESS")

ANSI_RESET = "\x1b[0m"
ANSI_DIM = "\x1b[2m"
ANSI_GREEN = "\x1b[32m"
ANSI_CYAN = "\x1b[36m"
ANSI_BOLD_RED = "\x1b[1;31m"
ANSI_BOLD_GREEN = "\x1b[1;32m"
ANSI_BOLD_YELLOW = "\x1b[1;33m"
ANSI_BOLD_BLUE = "\x1b[1;34m"
ANSI_BOLD_MAGENTA = "\x1b[1;35m"
ANSI_BOLD_CYAN = "\x1b[1;36m"

_WRITE_LOCK = threading.Lock()
_TAG_COLORS = {
    "qsign": ANSI_BOLD_CYAN,
    "qsign_worker": ANSI_BOLD_MAGENTA,
    "qsign-http": ANSI_BOLD_BLUE,
    "setup": ANSI_CYAN,
    "launcher": ANSI_BOLD_CYAN,
}


def init_console() -> None:
    if os.name == "nt":
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleOutputCP(65001)
            kernel32.SetConsoleCP(65001)
            for handle_id in (-11, -12):
                handle = kernel32.GetStdHandle(handle_id)
                if not handle or handle == -1:
                    continue
                mode = ctypes.c_uint32()
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def stream_supports_color(stream, force: bool | None = None) -> bool:
    if force is not None:
        return force
    if os.environ.get("NO_COLOR"):
        return False
    for key in ("CLICOLOR_FORCE", "FORCE_COLOR"):
        val = os.environ.get(key, "")
        if val and val != "0":
            return True
    if os.environ.get("CLICOLOR") == "0":
        return False
    if os.name != "nt" and os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    return bool(callable(isatty) and isatty())


def paint(text: str, ansi_code: str, use_color: bool) -> str:
    return f"{ansi_code}{text}{ANSI_RESET}" if (use_color and ansi_code) else text


def _tag_style(tag: str, levelno: int) -> str:
    if levelno >= logging.ERROR:
        return ANSI_BOLD_RED
    if levelno >= logging.WARNING:
        return ANSI_BOLD_YELLOW
    if levelno == SUCCESS_LEVEL:
        return ANSI_BOLD_GREEN
    return _TAG_COLORS.get(tag, ANSI_BOLD_CYAN)


def format_console_line(tag: str, message: str, levelno: int, use_color: bool, timestamp: str | None = None) -> str:
    clock = timestamp or time.strftime("%H:%M:%S", time.localtime())
    clock_part = paint(clock, ANSI_DIM, use_color)
    tag_part = paint(f"[{tag}]", _tag_style(tag, levelno), use_color)
    body = paint(message, ANSI_BOLD_RED, use_color) if levelno >= logging.ERROR else message
    return f"{clock_part} {tag_part} {body}" if body else f"{clock_part} {tag_part}"


class _UnifiedConsoleHandler(logging.Handler):
    def __init__(self, default_tag: str, force_color: bool | None = None, split_stderr: bool = True) -> None:
        super().__init__()
        self.default_tag = default_tag
        self.force_color = force_color
        self.split_stderr = split_stderr

    def emit(self, record: logging.LogRecord) -> None:
        try:
            stream = sys.stderr if (self.split_stderr and record.levelno >= logging.WARNING) else sys.stdout
            use_color = stream_supports_color(stream, self.force_color)
            tag = getattr(record, "tag", self.default_tag)
            clock = time.strftime("%H:%M:%S", time.localtime(record.created))
            line = format_console_line(tag, record.getMessage(), record.levelno, use_color, timestamp=clock)
            with _WRITE_LOCK:
                stream.write(line + "\n")
                stream.flush()
        except Exception:
            self.handleError(record)


class UnifiedLogger(logging.Logger):
    def success(self, msg: object, *args: object, **kwargs: object) -> None:
        if self.isEnabledFor(SUCCESS_LEVEL):
            self._log(SUCCESS_LEVEL, msg, args, **kwargs)


def get_logger(name: str, *, tag: str | None = None, level: int = logging.INFO,
               force_color: bool | None = None, split_stderr: bool = True) -> UnifiedLogger:
    prev_cls = logging.getLoggerClass()
    logging.setLoggerClass(UnifiedLogger)
    try:
        logger = logging.getLogger(name)
    finally:
        logging.setLoggerClass(prev_cls)
    if not isinstance(logger, UnifiedLogger):
        logger.__class__ = UnifiedLogger
    logger.setLevel(level)
    logger.propagate = False
    resolved_tag = tag or name.rsplit(".", 1)[-1]
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    logger.addHandler(_UnifiedConsoleHandler(resolved_tag, force_color=force_color, split_stderr=split_stderr))
    return logger


def format_http_status(status: str, use_color: bool) -> str:
    if status.startswith("2"):
        return paint(status, ANSI_GREEN, use_color)
    if status.startswith("3"):
        return paint(status, ANSI_CYAN, use_color)
    if status.startswith("4"):
        return paint(status, ANSI_BOLD_YELLOW, use_color)
    if status.startswith("5"):
        return paint(status, ANSI_BOLD_RED, use_color)
    return status
