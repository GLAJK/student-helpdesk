import logging
import sys

import structlog

from student_helpdesk.core.enums import LogLevel


def setup_logging(level: LogLevel, as_json: bool = False) -> None:
    """Every log line goes through structlog (key=value pairs, never a bare print()) to stderr.

    stdout is kept for a command's real output.

    Log ids, sizes and counts. Never log document text, questions or keys.
    """
    logging.basicConfig(format="%(message)s", stream=sys.stderr, level=logging.WARNING)
    logging.getLogger("student_helpdesk").setLevel(
        level.value
    )  # our code uses our level; libraries stay quiet

    renderer = (
        structlog.processors.JSONRenderer()
        if as_json
        else structlog.dev.ConsoleRenderer(colors=False)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="%H:%M:%S", utc=False),
            renderer,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )


def get_logger(name: str):
    return structlog.get_logger(name)
